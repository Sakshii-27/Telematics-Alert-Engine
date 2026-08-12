from pydantic import BaseModel
from datetime import datetime
from typing import Optional
from enum import Enum


class AlertStatus(str, Enum):
    ACTIVE = "ACTIVE"
    ACKNOWLEDGED = "ACKNOWLEDGED"
    RESOLVED = "RESOLVED"
    SUPPRESSED = "SUPPRESSED"
    ESCALATED = "ESCALATED"


class AlertBase(BaseModel):
    vehicle_id: str
    rule_id: int
    rule_name: str
    rule_type: str  # "SIMPLE" or "WINDOWED"
    message: str


class AlertCreate(AlertBase):
    pass


class AlertStatusUpdate(BaseModel):
    status: AlertStatus


class AlertResponse(AlertBase):
    id: int
    status: AlertStatus
    triggered_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True