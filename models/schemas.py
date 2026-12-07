from datetime import date, datetime

from pydantic import BaseModel


class SegmentSchema(BaseModel):
    id: int
    name: str
    price_per_day: int
    description: str | None = None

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
    price_per_day: int | None = None
    total_price: int | None = None
    created_at: datetime

    class Config:
        from_attributes = True


class ReservationDetailSchema(ReservationSchema):
    vehicle_name: str


class MessageRequest(BaseModel):
    message: str
    session_id: str | None = "web-default"
