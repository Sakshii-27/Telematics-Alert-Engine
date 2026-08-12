from sqlalchemy import Column, Integer, String, Float, DateTime
from ..database import Base
from datetime import datetime


class TelemetryRecord(Base):
    __tablename__ = "telemetry_records"

    id = Column(Integer, primary_key=True, index=True)
    vehicle_id = Column(String, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    vehicle_type = Column(String)
    speed_mph = Column(Float)
    fuel_level_percent = Column(Integer)
    engine_state = Column(String)
    odometer_miles = Column(Integer)
    latitude = Column(Float)
    longitude = Column(Float)