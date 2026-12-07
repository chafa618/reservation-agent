import asyncio

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from models.database import get_db
from models.schemas import MessageRequest, ReservationDetailSchema
from services.reservation_service import ReservationService

router = APIRouter(prefix="/api")


@router.get("/reservations", response_model=list[ReservationDetailSchema])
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
            price_per_day=r.price_per_day,
            total_price=r.total_price,
            created_at=r.created_at,
        )
        for r in reservations
    ]


@router.post("/agent/message")
async def agent_message(body: MessageRequest, request: Request):
    session_manager = request.app.state.session_manager
    if session_manager is None:
        return JSONResponse(
            status_code=503, content={"detail": "Agente no disponible: falta OPENAI_API_KEY."}
        )
    response = await asyncio.to_thread(
        session_manager.process_message, body.session_id, body.message
    )
    return {"response": response}
