from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from api.auth import require_admin
from models.database import get_db
from models.schemas import SegmentSchema
from services.reservation_service import ReservationService

router = APIRouter(prefix="/api/segments")


class SegmentCreate(BaseModel):
    name: str
    price_per_day: int
    description: str | None = None


class SegmentUpdate(BaseModel):
    price_per_day: int
    description: str | None = None


@router.get("", response_model=list[SegmentSchema])
def list_segments(db: Session = Depends(get_db)):
    return ReservationService(db).get_all_segments()


@router.post("", response_model=SegmentSchema, status_code=201)
def create_segment(
    body: SegmentCreate, db: Session = Depends(get_db), _: str = Depends(require_admin)
):
    return ReservationService(db).create_segment(body.name, body.price_per_day, body.description)


@router.put("/{segment_id}", response_model=SegmentSchema)
def update_segment(
    segment_id: int,
    body: SegmentUpdate,
    db: Session = Depends(get_db),
    _: str = Depends(require_admin),
):
    try:
        return ReservationService(db).update_segment(
            segment_id, body.price_per_day, body.description
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e


@router.delete("/{segment_id}", status_code=204)
def delete_segment(segment_id: int, db: Session = Depends(get_db), _: str = Depends(require_admin)):
    try:
        ReservationService(db).delete_segment(segment_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
