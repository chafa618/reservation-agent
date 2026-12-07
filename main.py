"""FastAPI application entry point."""

import sys
from contextlib import asynccontextmanager
from datetime import date

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import models.database as db_module
from agents.reservation_agent import AgentSessionManager
from api.admin import router as admin_router
from api.reservations import router as reservations_router
from api.segments import router as segments_router
from api.vehicles import router as vehicles_router
from config import settings
from models.database import Segment, Vehicle, init_db

DEMO_SEGMENTS = [
    {"name": "Economico", "price_per_day": 8000, "description": "Hatchbacks y modelos base"},
    {"name": "Plata", "price_per_day": 12000, "description": "Sedans AT de gama media-alta"},
    {"name": "SUV", "price_per_day": 15000, "description": "SUVs y crossovers"},
    {"name": "PickUp", "price_per_day": 18000, "description": "Camionetas y pickups"},
]

DEMO_VEHICLES = [
    {
        "name": "Toyota Corolla",
        "segment_name": "Plata",
        "transmission": "AT",
        "fuel_type": "NAFTA",
        "seats": 5,
        "available_from": date(2026, 1, 1),
        "available_to": date(2026, 12, 31),
    },
    {
        "name": "Ford Focus",
        "segment_name": "Economico",
        "transmission": "MT",
        "fuel_type": "NAFTA",
        "seats": 5,
        "available_from": date(2026, 1, 1),
        "available_to": date(2026, 12, 31),
    },
    {
        "name": "Chevrolet Cruze",
        "segment_name": "Plata",
        "transmission": "AT",
        "fuel_type": "GASOIL",
        "seats": 5,
        "available_from": date(2026, 1, 1),
        "available_to": date(2026, 12, 31),
    },
]


def _seed_demo_data() -> None:
    db = db_module.SessionLocal()
    try:
        if db.query(Segment).first():
            return
        segment_map = {}
        for s in DEMO_SEGMENTS:
            obj = Segment(**s)
            db.add(obj)
            db.flush()
            segment_map[s["name"]] = obj
        for v in DEMO_VEHICLES:
            vdata = {k: val for k, val in v.items() if k != "segment_name"}
            db.add(Vehicle(segment_id=segment_map[v["segment_name"]].id, **vdata))
        db.commit()
    finally:
        db.close()


def _build_session_manager() -> AgentSessionManager:
    if not settings.openai_api_key:
        print(
            "Advertencia: OPENAI_API_KEY no configurada. /api/agent/message no estará disponible.",
            file=sys.stderr,
        )
        return None

    from langchain_openai import ChatOpenAI

    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0, api_key=settings.openai_api_key)
    return AgentSessionManager(db_factory=db_module.SessionLocal, llm=llm)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db(settings.database_url)
    _seed_demo_data()
    session_manager = _build_session_manager()
    app.state.session_manager = session_manager

    bot_app = None
    if settings.telegram_token and session_manager:
        from telegram_bot import build_bot_app

        bot_app = build_bot_app(session_manager)
        await bot_app.initialize()
        await bot_app.start()
        await bot_app.updater.start_polling(drop_pending_updates=True)

    yield

    if bot_app:
        await bot_app.updater.stop()
        await bot_app.stop()
        await bot_app.shutdown()


app = FastAPI(title="Reservation Agent API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(reservations_router)
app.include_router(vehicles_router)
app.include_router(segments_router)
app.include_router(admin_router)


@app.get("/")
def root():
    return {"status": "ok", "admin": "/admin", "api": "/api/reservations"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=settings.port, reload=settings.debug)
