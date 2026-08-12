from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, Enum
from ..database import Base
from datetime import datetime
import enum


class RuleType(str, enum.Enum):
    SIMPLE = "SIMPLE"
    WINDOWED = "WINDOWED"


class TelemetryField(str, enum.Enum):
    SPEED_MPH = "speed_mph"
    FUEL_LEVEL_PERCENT = "fuel_level_percent"
    ODOMETER_MILES = "odometer_miles"


class Operator(str, enum.Enum):
    GT = ">"
    LT = "<"
    GTE = ">="
    LTE = "<="
    EQ = "=="
    NE = "!="


class AlertRule(Base):
    __tablename__ = "alert_rules"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)

    # Optional: NULL means applies to all vehicle types
    vehicle_type = Column(String, nullable=True, index=True)

    rule_type = Column(Enum(RuleType), nullable=False)
    telemetry_field = Column(Enum(TelemetryField), nullable=False)
    operator = Column(Enum(Operator), nullable=False)
    threshold = Column(Float, nullable=False)

    # Only for WINDOWED rules (e.g., 300 = 5 minutes)
    window_seconds = Column(Integer, nullable=True)

    is_active = Column(Boolean, default=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)