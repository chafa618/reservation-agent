import pytest
from datetime import date
from models.database import Vehicle, Reservation
from services.reservation_service import ReservationService
from agents.tools import create_tools
from agents.mock_agent import MockAgentExecutor


@pytest.fixture
def service(test_db, test_segment):
    test_db.add(Vehicle(name="Toyota Corolla", segment_id=test_segment.id, transmission="AT", fuel_type="NAFTA", seats=5, available_from=date(2026, 1, 1), available_to=date(2026, 12, 31)))
    test_db.add(Vehicle(name="Ford Focus",     segment_id=test_segment.id, transmission="MT", fuel_type="NAFTA", seats=5, available_from=date(2026, 1, 1), available_to=date(2026, 12, 31)))
    test_db.commit()
    return ReservationService(test_db)


@pytest.fixture
def tools(service):
    return {t.name: t for t in create_tools(service)}


@pytest.fixture
def agent(service):
    return MockAgentExecutor(service)


# --- Tool tests ---

def test_list_vehicles_tool(tools):
    result = tools["list_vehicles"].run({})
    assert "Toyota Corolla" in result
    assert "Ford Focus" in result


def test_check_availability_tool_available(tools):
    result = tools["check_availability"].run({
        "vehicle_name": "Corolla",
        "start_date": "2026-02-01",
        "end_date": "2026-02-05",
    })
    assert "disponible" in result.lower()


def test_check_availability_tool_not_found(tools):
    result = tools["check_availability"].run({
        "vehicle_name": "Ferrari",
        "start_date": "2026-02-01",
        "end_date": "2026-02-05",
    })
    assert "no se encontró" in result.lower()


def test_create_reservation_tool_success(tools):
    result = tools["create_reservation"].run({
        "vehicle_name": "Corolla",
        "customer_name": "Juan Pérez",
        "customer_phone": "+5491234567890",
        "start_date": "2026-02-01",
        "end_date": "2026-02-05",
    })
    assert "confirmada" in result.lower()
    assert "Juan Pérez" in result


def test_create_reservation_tool_conflict(tools):
    tools["create_reservation"].run({
        "vehicle_name": "Corolla",
        "customer_name": "Juan",
        "customer_phone": "+54911",
        "start_date": "2026-02-01",
        "end_date": "2026-02-05",
    })
    result = tools["create_reservation"].run({
        "vehicle_name": "Corolla",
        "customer_name": "Maria",
        "customer_phone": "+54922",
        "start_date": "2026-02-03",
        "end_date": "2026-02-07",
    })
    assert "no se pudo" in result.lower()


# --- Mock agent tests ---

def _chat(agent, message):
    return agent.invoke({"input": message})["output"]


def test_mock_agent_list_vehicles(agent):
    response = _chat(agent, "qué autos tienen?")
    assert "Toyota Corolla" in response


def test_mock_agent_full_booking_flow(agent):
    _chat(agent, "quiero reservar un auto")
    _chat(agent, "Toyota Corolla")
    _chat(agent, "2026-12-01")
    _chat(agent, "2026-12-05")
    _chat(agent, "Juan Pérez")
    _chat(agent, "+5491234567890")
    response = _chat(agent, "sí")
    assert "confirmada" in response.lower()
    assert "#1" in response


def test_mock_agent_cancel_reservation(agent):
    _chat(agent, "quiero reservar un auto")
    _chat(agent, "Ford Focus")
    _chat(agent, "2026-11-01")
    _chat(agent, "2026-11-03")
    _chat(agent, "Ana")
    _chat(agent, "+54933")
    response = _chat(agent, "no")
    assert "cancelada" in response.lower()


def test_mock_agent_unknown_input(agent):
    response = _chat(agent, "asdfghjkl 1234")
    assert isinstance(response, str)
    assert len(response) > 0


def test_mock_agent_check_availability(agent):
    response = _chat(agent, "disponibilidad Corolla 2026-06-01 2026-06-05")
    assert "disponible" in response.lower()
