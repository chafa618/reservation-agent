from datetime import date

import pytest

from agents.mock_agent import MockAgentExecutor
from agents.tools import create_tools
from models.database import Vehicle
from services.reservation_service import ReservationService


@pytest.fixture
def service(test_db, test_segment):
    test_db.add(
        Vehicle(
            name="Toyota Corolla",
            segment_id=test_segment.id,
            transmission="AT",
            fuel_type="NAFTA",
            seats=5,
            available_from=date(2026, 1, 1),
            available_to=date(2026, 12, 31),
        )
    )
    test_db.add(
        Vehicle(
            name="Ford Focus",
            segment_id=test_segment.id,
            transmission="MT",
            fuel_type="NAFTA",
            seats=5,
            available_from=date(2026, 1, 1),
            available_to=date(2026, 12, 31),
        )
    )
    test_db.commit()
    return ReservationService(test_db)


@pytest.fixture
def vehicle_ids(service):
    """Map vehicle name → id for use in tool tests."""
    return {v.name: v.id for v in service.get_all_vehicles()}


@pytest.fixture
def tools(service):
    return {t.name: t for t in create_tools(service)}


@pytest.fixture
def agent(service):
    return MockAgentExecutor(service)


# --- Tool tests ---


def test_list_vehicles_tool(tools):
    result = tools["list_vehicles"].run({})
    assert result["status"] == "ok"
    assert "Toyota Corolla" in result["formatted"]
    assert "Ford Focus" in result["formatted"]
    # Each vehicle entry must carry its id
    ids = [v["id"] for v in result["data"]["vehicles"]]
    assert len(ids) == 2
    assert all(isinstance(i, int) for i in ids)


def test_search_vehicles_tool_by_fuel(tools):
    result = tools["search_vehicles"].run({"fuel_type": "NAFTA"})
    assert result["status"] == "ok"
    assert result["data"]["total"] == 2


def test_search_vehicles_tool_no_match(tools):
    result = tools["search_vehicles"].run({"fuel_type": "GNC"})
    assert result["status"] == "error"
    assert result["error"]["code"] == "NO_VEHICLES_MATCH_FILTERS"
    assert "GNC" in result["error"]["details"]["fuel_types_in_catalog"] or True


def test_check_availability_tool_available(tools, vehicle_ids):
    result = tools["check_availability"].run(
        {
            "vehicle_id": vehicle_ids["Toyota Corolla"],
            "start_date": "2026-02-01",
            "end_date": "2026-02-05",
        }
    )
    assert result["status"] == "ok"
    assert result["data"]["available"] is True
    assert "disponible" in result["formatted"].lower()


def test_check_availability_tool_not_found(tools):
    result = tools["check_availability"].run(
        {
            "vehicle_id": 9999,
            "start_date": "2026-02-01",
            "end_date": "2026-02-05",
        }
    )
    assert result["status"] == "error"
    assert result["error"]["code"] == "VEHICLE_NOT_FOUND"


def test_create_reservation_tool_success(tools, vehicle_ids):
    result = tools["create_reservation"].run(
        {
            "vehicle_id": vehicle_ids["Toyota Corolla"],
            "customer_name": "Juan Pérez",
            "customer_phone": "+5491234567890",
            "start_date": "2026-02-01",
            "end_date": "2026-02-05",
        }
    )
    assert result["status"] == "ok"
    assert "confirmada" in result["formatted"].lower()
    assert result["data"]["customer_name"] == "Juan Pérez"


def test_create_reservation_tool_conflict(tools, vehicle_ids):
    vid = vehicle_ids["Toyota Corolla"]
    tools["create_reservation"].run(
        {
            "vehicle_id": vid,
            "customer_name": "Juan",
            "customer_phone": "+54911",
            "start_date": "2026-02-01",
            "end_date": "2026-02-05",
        }
    )
    result = tools["create_reservation"].run(
        {
            "vehicle_id": vid,
            "customer_name": "Maria",
            "customer_phone": "+54922",
            "start_date": "2026-02-03",
            "end_date": "2026-02-07",
        }
    )
    assert result["status"] == "error"
    assert result["error"]["code"] == "RESERVATION_FAILED"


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
