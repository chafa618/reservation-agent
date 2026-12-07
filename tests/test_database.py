from datetime import date

from models.database import Reservation, Vehicle


def test_vehicle_creation(test_db, test_segment):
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
    assert vehicle.id is not None
    assert vehicle.name == "Toyota Corolla"


def test_reservation_creation(test_db, test_segment):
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

    reservation = Reservation(
        vehicle_id=vehicle.id,
        customer_name="Juan",
        customer_phone="+5491234567890",
        start_date=date(2026, 2, 1),
        end_date=date(2026, 2, 5),
    )
    test_db.add(reservation)
    test_db.commit()
    assert reservation.id is not None
    assert reservation.vehicle_id == vehicle.id


def test_reservation_vehicle_relationship(test_db, test_segment):
    vehicle = Vehicle(
        name="Ford Focus",
        segment_id=test_segment.id,
        transmission="MT",
        fuel_type="NAFTA",
        seats=5,
        available_from=date(2026, 1, 1),
        available_to=date(2026, 12, 31),
    )
    test_db.add(vehicle)
    test_db.commit()

    reservation = Reservation(
        vehicle_id=vehicle.id,
        customer_name="Maria",
        customer_phone="+5499999999",
        start_date=date(2026, 3, 1),
        end_date=date(2026, 3, 3),
    )
    test_db.add(reservation)
    test_db.commit()

    test_db.refresh(reservation)
    assert reservation.vehicle.name == "Ford Focus"
