from pydantic import BaseModel
from datetime import date, datetime
from typing import Optional


class VehicleSchema(BaseModel):
    id: int
    name: str
    available_from: date
    available_to: date

    class Config:
        from_attributes = True


class ReservationSchema(BaseModel):
    id: int
    vehicle_id: int
    customer_name: str
    customer_phone: str
    start_date: date
    end_date: date
    created_at: datetime

    class Config:
        from_attributes = True
