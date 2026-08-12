from typing import List
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from ..models.rules import AlertRule, RuleType, TelemetryField, Operator
from ..models.telemetry import TelemetryRecord


def get_field_value(record: TelemetryRecord, field: TelemetryField):
    """Get the value of a telemetry field from a record."""
    if field == TelemetryField.SPEED_MPH:
        return record.speed_mph
    elif field == TelemetryField.FUEL_LEVEL_PERCENT:
        return record.fuel_level_percent
    elif field == TelemetryField.ODOMETER_MILES:
        return record.odometer_miles
    return None


def evaluate_condition(value: float, operator: Operator, threshold: float) -> bool:
    """Evaluate a single condition against operator."""
    if operator == Operator.GT:
        return value > threshold
    elif operator == Operator.LT:
        return value < threshold
    elif operator == Operator.GTE:
        return value >= threshold
    elif operator == Operator.LTE:
        return value <= threshold
    elif operator == Operator.EQ:
        return value == threshold
    elif operator == Operator.NE:
        return value != threshold
    return False


def evaluate_simple_rule(rule: AlertRule, value: float) -> bool:
    """Evaluate a SIMPLE rule (immediate check)."""
    return evaluate_condition(value, rule.operator, rule.threshold)


def evaluate_windowed_rule(rule: AlertRule, vehicle_id: str, db: Session) -> bool:
    """
    Evaluate a WINDOWED rule by checking historical data.
    Returns True if condition is violated for the entire window.
    """
    # Fetch latest record for this vehicle to calculate the window relative to actual data
    latest_record = db.query(TelemetryRecord).filter(
        TelemetryRecord.vehicle_id == vehicle_id
    ).order_by(TelemetryRecord.timestamp.desc()).first()

    if not latest_record:
        return False

    window_start = latest_record.timestamp - timedelta(seconds=rule.window_seconds)

    # Fetch telemetry records in the window for this vehicle
    records = db.query(TelemetryRecord).filter(
        TelemetryRecord.vehicle_id == vehicle_id,
        TelemetryRecord.timestamp >= window_start
    ).order_by(TelemetryRecord.timestamp.asc()).all()

    if len(records) < 3:
        # Insufficient data points
        return False

    # Check for gaps (allow up to 120 seconds between pings to handle network jitter)
    for i in range(1, len(records)):
        gap = (records[i].timestamp - records[i-1].timestamp).total_seconds()
        if gap > 120:
            return False  # Gap too large, can't reliably evaluate

    # Check if ALL records violate the condition
    for record in records:
        value = get_field_value(record, rule.telemetry_field)
        if value is None or not evaluate_condition(value, rule.operator, rule.threshold):
            return False

    return True


def evaluate_telemetry(
    vehicle_id: str,
    vehicle_type: str,
    speed_mph: float,
    fuel_level_percent: int,
    odometer_miles: int,
    db: Session
) -> List[dict]:
    """
    Evaluate incoming telemetry against all active rules.
    Returns list of triggered alerts.
    """
    alerts = []

    # Normalize incoming vehicle_type to lowercase for case-insensitive matching
    vehicle_type_lower = vehicle_type.lower() if vehicle_type else None

    # Get all active rules (global rules + vehicle-type-specific rules)
    rules = db.query(AlertRule).filter(
        AlertRule.is_active == True,
        (AlertRule.vehicle_type == None) | (AlertRule.vehicle_type == vehicle_type_lower)
    ).all()

    for rule in rules:
        triggered = False
        message = ""

        if rule.rule_type == RuleType.SIMPLE:
            # Get the current value based on telemetry_field
            if rule.telemetry_field == TelemetryField.SPEED_MPH:
                value = speed_mph
            elif rule.telemetry_field == TelemetryField.FUEL_LEVEL_PERCENT:
                value = fuel_level_percent
            elif rule.telemetry_field == TelemetryField.ODOMETER_MILES:
                value = odometer_miles
            else:
                continue

            triggered = evaluate_simple_rule(rule, value)
            if triggered:
                message = f"{rule.telemetry_field.value} {value} {rule.operator.value} {rule.threshold}"

        elif rule.rule_type == RuleType.WINDOWED:
            triggered = evaluate_windowed_rule(rule, vehicle_id, db)
            if triggered:
                message = f"{rule.telemetry_field.value} {rule.operator.value} {rule.threshold} for {rule.window_seconds}s"

        if triggered:
            alerts.append({
                "rule_id": rule.id,
                "rule_name": rule.name,
                "rule_type": rule.rule_type.value,  # Include rule type
                "message": message
            })

    return alerts