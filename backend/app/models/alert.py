from sqlalchemy import Column, Integer, String, DateTime, Enum
from ..database import Base
from datetime import datetime
import enum


class AlertStatus(str, enum.Enum):
    ACTIVE = "ACTIVE"
    ACKNOWLEDGED = "ACKNOWLEDGED"
    RESOLVED = "RESOLVED"
    SUPPRESSED = "SUPPRESSED"
    ESCALATED = "ESCALATED"


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True)
    vehicle_id = Column(String, index=True)
    rule_id = Column(Integer, index=True)
    rule_name = Column(String)
    rule_type = Column(String)  # "SIMPLE" or "WINDOWED"
    status = Column(Enum(AlertStatus), default=AlertStatus.ACTIVE)
    message = Column(String)
    triggered_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)