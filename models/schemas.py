from pydantic import BaseModel
from datetime import date, datetime
from typing import Optional


class SegmentSchema(BaseModel):
    id: int
    name: str
    price_per_day: int
    description: Optional[str] = None

    class Config:
        from_attributes = True


class VehicleSchema(BaseModel):
    id: int
    name: str
    segment: SegmentSchema
    transmission: str
    fuel_type: str
    seats: int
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


class ReservationDetailSchema(ReservationSchema):
    vehicle_name: str


class MessageRequest(BaseModel):
    message: str
    session_id: Optional[str] = "web-default"
