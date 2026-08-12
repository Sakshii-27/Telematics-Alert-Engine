from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime, timedelta, timezone
from ..database import get_db
from ..schemas.telemetry import Vehicle
from ..models.telemetry import TelemetryRecord
from ..models.alert import Alert, AlertStatus
from ..services.alert_engine import evaluate_telemetry

router = APIRouter()

MAX_FUTURE_SECONDS = 300  # 5 minutes
SLA_THRESHOLD_MINUTES = 15  # Escalate if ACTIVE for more than 15 minutes


@router.post("/api/v1/telemetry")
async def receive_telemetry(data: Vehicle, db: Session = Depends(get_db)):
    if data.timestamp.tzinfo is not None:
        data.timestamp = data.timestamp.astimezone(timezone.utc).replace(tzinfo=None)

    # Validate timestamp - reject if more than 5 minutes in the future
    now = datetime.utcnow()
    max_allowed = now + timedelta(seconds=MAX_FUTURE_SECONDS)

    if data.timestamp > max_allowed:
        raise HTTPException(
            status_code=400,
            detail=f"Timestamp cannot be more than {MAX_FUTURE_SECONDS} seconds in the future. "
                   f"Received: {data.timestamp}, Server time: {now}"
        )

    # Store telemetry data
    telemetry_record = TelemetryRecord(
        vehicle_id=data.vehicle_id,
        timestamp=data.timestamp,
        vehicle_type=data.vehicle_type,
        speed_mph=data.speed_mph,
        fuel_level_percent=data.fuel_level_percent,
        engine_state=data.engine_state,
        odometer_miles=data.odometer_miles,
        latitude=data.latitude,
        longitude=data.longitude
    )
    db.add(telemetry_record)
    db.commit()
    db.refresh(telemetry_record)

    # Evaluate against rules
    alerts = evaluate_telemetry(
        vehicle_id=data.vehicle_id,
        vehicle_type=data.vehicle_type,
        speed_mph=data.speed_mph,
        fuel_level_percent=data.fuel_level_percent,
        odometer_miles=data.odometer_miles,
        db=db
    )

    # Get IDs of triggered rules
    triggered_rule_ids = [alert["rule_id"] for alert in alerts]

    # Get all ACTIVE alerts for this vehicle
    active_alerts = db.query(Alert).filter(
        Alert.vehicle_id == data.vehicle_id,
        Alert.status == AlertStatus.ACTIVE
    ).all()

    # Auto-resolve alerts where rule is no longer triggered
    for active_alert in active_alerts:
        if active_alert.rule_id not in triggered_rule_ids:
            active_alert.status = AlertStatus.RESOLVED
            db.commit()

    # Auto-escalate ACTIVE alerts that have exceeded SLA threshold
    all_active_alerts = db.query(Alert).filter(
        Alert.status == AlertStatus.ACTIVE
    ).all()

    sla_threshold = now - timedelta(minutes=SLA_THRESHOLD_MINUTES)
    for alert in all_active_alerts:
        if alert.triggered_at < sla_threshold:
            alert.status = AlertStatus.ESCALATED
            alert.message = f"[AUTO-ESCALATED] {alert.message}"
            db.commit()

    # Persist new alerts to database (avoid duplicates)
    saved_alerts = []
    for alert in alerts:
        # Check if an ACTIVE alert already exists for this vehicle + rule
        existing_alert = db.query(Alert).filter(
            Alert.vehicle_id == data.vehicle_id,
            Alert.rule_id == alert["rule_id"],
            Alert.status == AlertStatus.ACTIVE
        ).first()

        if existing_alert:
            # Update timestamp instead of creating duplicate
            existing_alert.message = alert["message"]
            db.commit()
            db.refresh(existing_alert)
            saved_alerts.append({
                "id": existing_alert.id,
                "vehicle_id": existing_alert.vehicle_id,
                "rule_id": existing_alert.rule_id,
                "rule_name": existing_alert.rule_name,
                "rule_type": existing_alert.rule_type,
                "status": existing_alert.status,
                "message": existing_alert.message,
                "triggered_at": existing_alert.triggered_at.isoformat()
            })
        else:
            # Create new alert
            db_alert = Alert(
                vehicle_id=data.vehicle_id,
                rule_id=alert["rule_id"],
                rule_name=alert["rule_name"],
                rule_type=alert["rule_type"],
                message=alert["message"],
                status=AlertStatus.ACTIVE
            )
            db.add(db_alert)
            db.commit()
            db.refresh(db_alert)
            saved_alerts.append({
                "id": db_alert.id,
                "vehicle_id": db_alert.vehicle_id,
                "rule_id": db_alert.rule_id,
                "rule_name": db_alert.rule_name,
                "rule_type": db_alert.rule_type,
                "status": db_alert.status,
                "message": db_alert.message,
                "triggered_at": db_alert.triggered_at.isoformat()
            })

    return {
        "status": "received",
        "vehicle_id": data.vehicle_id,
        "record_id": telemetry_record.id,
        "alerts_triggered": len(saved_alerts),
        "alerts": saved_alerts
    }