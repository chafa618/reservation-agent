from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from api.auth import require_admin
from models.database import get_db
from models.schemas import VehicleSchema
from services.reservation_service import ReservationService

router = APIRouter(prefix="/api/vehicles")


class VehicleCreate(BaseModel):
    name: str
    segment_id: int
    transmission: str
    fuel_type: str
    seats: int
    available_from: date
    available_to: date


class VehicleUpdate(BaseModel):
    name: str | None = None
    segment_id: int | None = None
    transmission: str | None = None
    fuel_type: str | None = None
    seats: int | None = None
    available_from: date | None = None
    available_to: date | None = None


@router.get("", response_model=list[VehicleSchema])
def list_vehicles(db: Session = Depends(get_db)):
    return ReservationService(db).get_all_vehicles()


@router.post("", response_model=VehicleSchema, status_code=201)
def create_vehicle(
    body: VehicleCreate, db: Session = Depends(get_db), _: str = Depends(require_admin)
):
    try:
        return ReservationService(db).create_vehicle(
            name=body.name,
            segment_id=body.segment_id,
            transmission=body.transmission,
            fuel_type=body.fuel_type,
            seats=body.seats,
            available_from=body.available_from,
            available_to=body.available_to,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@router.put("/{vehicle_id}", response_model=VehicleSchema)
def update_vehicle(
    vehicle_id: int,
    body: VehicleUpdate,
    db: Session = Depends(get_db),
    _: str = Depends(require_admin),
):
    try:
        return ReservationService(db).update_vehicle(
            vehicle_id, **body.model_dump(exclude_none=True)
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e


@router.delete("/{vehicle_id}", status_code=204)
def delete_vehicle(vehicle_id: int, db: Session = Depends(get_db), _: str = Depends(require_admin)):
    try:
        ReservationService(db).delete_vehicle(vehicle_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
