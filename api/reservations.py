from typing import List
from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session
from models.database import get_db
from models.schemas import ReservationDetailSchema, MessageRequest
from services.reservation_service import ReservationService

router = APIRouter(prefix="/api")


@router.get("/reservations", response_model=List[ReservationDetailSchema])
def get_reservations(db: Session = Depends(get_db)):
    service = ReservationService(db)
    reservations = service.get_all_reservations()
    return [
        ReservationDetailSchema(
            id=r.id,
            vehicle_id=r.vehicle_id,
            vehicle_name=r.vehicle.name if r.vehicle else "Desconocido",
            customer_name=r.customer_name,
            customer_phone=r.customer_phone,
            start_date=r.start_date,
            end_date=r.end_date,
            created_at=r.created_at,
        )
        for r in reservations
    ]


@router.post("/agent/message")
async def agent_message(body: MessageRequest, request: Request):
    session_manager = request.app.state.session_manager
    response = session_manager.process_message(body.session_id, body.message)
    return {"response": response}
