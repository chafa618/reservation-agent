import os
from datetime import date

import pytest
from deepeval.test_case import ToolCall
from langchain.callbacks.base import BaseCallbackHandler
from langchain_openai import ChatOpenAI
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import models.database as db_module
from agents.reservation_agent import create_agent
from models.database import Base, Segment, Vehicle


class ToolTracer(BaseCallbackHandler):
    def __init__(self):
        self.calls: list[ToolCall] = []

    def reset(self):
        self.calls = []

    def on_tool_start(self, serialized, input_str, **kwargs):
        self.calls.append(ToolCall(name=serialized["name"]))


@pytest.fixture
def eval_db():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    db = Session()
    seg = Segment(name="Plata", price_per_day=12000, description="Sedans AT")
    seg2 = Segment(name="Economico", price_per_day=8000, description="Hatchbacks")
    db.add_all([seg, seg2])
    db.flush()
    db.add(
        Vehicle(
            name="Toyota Corolla",
            segment_id=seg.id,
            transmission="AT",
            fuel_type="NAFTA",
            seats=5,
            available_from=date(2026, 1, 1),
            available_to=date(2026, 12, 31),
        )
    )
    db.add(
        Vehicle(
            name="Ford Focus",
            segment_id=seg2.id,
            transmission="MT",
            fuel_type="NAFTA",
            seats=5,
            available_from=date(2026, 1, 1),
            available_to=date(2026, 12, 31),
        )
    )
    db.commit()
    db_module.SessionLocal = Session
    yield Session
    db.close()
    engine.dispose()


@pytest.fixture
def real_agent(eval_db):
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        pytest.skip("OPENAI_API_KEY no configurada")
    from services.reservation_service import ReservationService

    tracer = ToolTracer()
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0, api_key=api_key)
    db = eval_db()
    service = ReservationService(db)
    executor = create_agent(service, llm)
    yield executor, tracer
    db.close()
