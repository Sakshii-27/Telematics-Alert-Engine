from pydantic import BaseModel
from datetime import datetime
from typing import Optional
from enum import Enum


class RuleType(str, Enum):
    SIMPLE = "SIMPLE"
    WINDOWED = "WINDOWED"


class TelemetryField(str, Enum):
    SPEED_MPH = "speed_mph"
    FUEL_LEVEL_PERCENT = "fuel_level_percent"
    ODOMETER_MILES = "odometer_miles"


class Operator(str, Enum):
    GT = ">"
    LT = "<"
    GTE = ">="
    LTE = "<="
    EQ = "=="
    NE = "!="


class AlertRuleBase(BaseModel):
    name: str
    vehicle_type: Optional[str] = None  # NULL = applies to all vehicle types
    rule_type: RuleType
    telemetry_field: TelemetryField
    operator: Operator
    threshold: float
    window_seconds: Optional[int] = None  # Only for WINDOWED rules
    is_active: bool = True


class AlertRuleCreate(AlertRuleBase):
    pass


class AlertRuleUpdate(BaseModel):
    name: Optional[str] = None
    vehicle_type: Optional[str] = None
    rule_type: Optional[RuleType] = None
    telemetry_field: Optional[TelemetryField] = None
    operator: Optional[Operator] = None
    threshold: Optional[float] = None
    window_seconds: Optional[int] = None
    is_active: Optional[bool] = None


class AlertRuleResponse(AlertRuleBase):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True