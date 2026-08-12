from pydantic import BaseModel
from datetime import datetime


class Vehicle(BaseModel):
    vehicle_id: str
    timestamp: datetime
    vehicle_type: str
    speed_mph: float
    fuel_level_percent: int
    engine_state: str
    odometer_miles: int
    latitude: float
    longitude: float