from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import main as app_module
import models.database as db_module
from agents.mock_agent import MockAgentExecutor
from models.database import Base, Reservation, Vehicle, get_db
from services.reservation_service import ReservationService


@pytest.fixture
def client(tmp_path):
    db_path = tmp_path / "test.db"
    engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    TestSession = sessionmaker(bind=engine)

    # override_get_db reads db_module.SessionLocal dynamically so it always uses
    # whatever session factory is current — even after lifespan resets it
    def override_get_db():
        db = db_module.SessionLocal()
        try:
            yield db
        finally:
            db.close()

    app_module.app.dependency_overrides[get_db] = override_get_db

    service_db = None
    with TestClient(app_module.app) as c:
        # lifespan has already run and reset db_module.SessionLocal to prod;
        # override it now so all subsequent DB access goes to the test DB
        db_module.SessionLocal = TestSession

        seed_db = TestSession()
        from models.database import Segment

        seg = Segment(name="Plata", price_per_day=12000, description="Sedans AT")
        seed_db.add(seg)
        seed_db.flush()
        seed_db.add(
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
        seed_db.commit()
        seed_db.close()

        service_db = TestSession()
        mock = MockAgentExecutor(ReservationService(service_db))

        class _FakeSessionManager:
            def process_message(self, user_id, message):
                return mock.invoke({"input": message})["output"]

        app_module.app.state.session_manager = _FakeSessionManager()

        yield c

    app_module.app.dependency_overrides.clear()
    if service_db:
        service_db.close()
    engine.dispose()


def test_root(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_get_reservations_empty(client):
    response = client.get("/api/reservations")
    assert response.status_code == 200
    assert response.json() == []


def test_get_reservations_with_data(client):
    db = db_module.SessionLocal()
    vehicle = db.query(Vehicle).filter(Vehicle.name.ilike("%Corolla%")).first()
    db.add(
        Reservation(
            vehicle_id=vehicle.id,
            customer_name="Juan",
            customer_phone="+54911",
            start_date=date(2026, 2, 1),
            end_date=date(2026, 2, 5),
        )
    )
    db.commit()
    db.close()

    response = client.get("/api/reservations")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["vehicle_name"] == "Toyota Corolla"
    assert data[0]["customer_name"] == "Juan"


def test_agent_message_endpoint(client):
    response = client.post("/api/agent/message", json={"message": "qué autos tienen?"})
    assert response.status_code == 200
    assert "response" in response.json()
    assert "Toyota Corolla" in response.json()["response"]


def test_admin_page(client):
    from config import settings

    response = client.get("/admin", auth=(settings.admin_username, settings.admin_password))
    assert response.status_code == 200
    assert "Reservas" in response.text
