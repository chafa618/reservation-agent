from datetime import date

import pytest

from models.database import Reservation, Vehicle
from services.reservation_service import ReservationService


@pytest.fixture
def service(test_db, test_segment):
    vehicle = Vehicle(
        name="Toyota Corolla",
        segment_id=test_segment.id,
        transmission="AT",
        fuel_type="NAFTA",
        seats=5,
        available_from=date(2026, 1, 1),
        available_to=date(2026, 12, 31),
    )
    test_db.add(vehicle)
    test_db.commit()
    test_db.refresh(vehicle)
    return ReservationService(test_db)


def _corolla_id(service) -> int:
    return service.get_all_vehicles()[0].id


def test_get_all_vehicles(service):
    vehicles = service.get_all_vehicles()
    assert len(vehicles) == 1
    assert vehicles[0].name == "Toyota Corolla"


def test_get_vehicle_by_name_exact(service):
    vehicle = service.get_vehicle_by_name("Toyota Corolla")
    assert vehicle is not None
    assert vehicle.name == "Toyota Corolla"


def test_get_vehicle_by_name_partial(service):
    vehicle = service.get_vehicle_by_name("Corolla")
    assert vehicle is not None


def test_get_vehicle_by_name_not_found(service):
    assert service.get_vehicle_by_name("Ferrari") is None


def test_check_availability_free_slot(service):
    vid = _corolla_id(service)
    assert service.check_availability(vid, "2026-02-01", "2026-02-05") is True


def test_check_availability_conflict(service, test_db):
    vid = _corolla_id(service)
    test_db.add(
        Reservation(
            vehicle_id=vid,
            customer_name="Juan",
            customer_phone="+54911",
            start_date=date(2026, 2, 1),
            end_date=date(2026, 2, 5),
        )
    )
    test_db.commit()

    # Overlaps existing reservation
    assert service.check_availability(vid, "2026-02-03", "2026-02-07") is False


def test_check_availability_adjacent_ok(service, test_db):
    vid = _corolla_id(service)
    test_db.add(
        Reservation(
            vehicle_id=vid,
            customer_name="Juan",
            customer_phone="+54911",
            start_date=date(2026, 2, 1),
            end_date=date(2026, 2, 5),
        )
    )
    test_db.commit()

    # Starts exactly when previous ends — should be available
    assert service.check_availability(vid, "2026-02-06", "2026-02-10") is True


def test_check_availability_outside_vehicle_window(service):
    vid = _corolla_id(service)
    # Vehicle only available through 2026-12-31
    assert service.check_availability(vid, "2027-01-01", "2027-01-05") is False


def test_check_availability_unknown_vehicle(service):
    assert service.check_availability(9999, "2026-02-01", "2026-02-05") is False


def test_create_reservation_success(service):
    vid = _corolla_id(service)
    reservation = service.create_reservation(
        vehicle_id=vid,
        customer_name="Juan Pérez",
        customer_phone="+5491234567890",
        start_date="2026-02-01",
        end_date="2026-02-05",
    )
    assert reservation.id is not None
    assert reservation.customer_name == "Juan Pérez"


def test_create_reservation_double_booking_raises(service):
    vid = _corolla_id(service)
    service.create_reservation(vid, "Juan", "+54911", "2026-02-01", "2026-02-05")

    with pytest.raises(ValueError, match="no está disponible"):
        service.create_reservation(vid, "Maria", "+54922", "2026-02-03", "2026-02-07")


def test_create_reservation_unknown_vehicle_raises(service):
    with pytest.raises(ValueError, match="no encontrado"):
        service.create_reservation(9999, "Juan", "+54911", "2026-02-01", "2026-02-05")


def test_get_all_reservations_ordered(service):
    vid = _corolla_id(service)
    service.create_reservation(vid, "Maria", "+54922", "2026-03-01", "2026-03-03")
    service.create_reservation(vid, "Juan", "+54911", "2026-02-01", "2026-02-05")

    reservations = service.get_all_reservations()
    assert reservations[0].start_date < reservations[1].start_date
