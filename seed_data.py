"""Populate the DB with realistic demo data.

Run:  uv run python seed_data.py [--db PATH]

Drops and recreates all data each time so the state is always predictable.
"""

import argparse
from datetime import date

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from config import settings
from models.database import Base, Reservation, Segment, Vehicle

# ---------------------------------------------------------------------------
# Reference date: 2026-11-26
# ---------------------------------------------------------------------------

SEGMENTS = [
    {"name": "Economico", "price_per_day": 8000, "description": "Hatchbacks y modelos base"},
    {"name": "Plata", "price_per_day": 12000, "description": "Sedans AT de gama media-alta"},
    {"name": "SUV", "price_per_day": 15000, "description": "SUVs y crossovers"},
    {"name": "PickUp", "price_per_day": 18000, "description": "Camionetas y pickups"},
]

# (name, segment_name, transmission, fuel_type, seats, available_from, available_to)
VEHICLES = [
    # id 1 — ocupado ahora
    ("Toyota Corolla", "Plata", "AT", "NAFTA", 5, date(2026, 1, 1), date(2026, 12, 31)),
    # id 2 — libre hoy, reserva futura
    ("Ford Focus", "Economico", "MT", "NAFTA", 5, date(2026, 1, 1), date(2026, 12, 31)),
    # id 3 — múltiples reservas con gaps
    ("Honda Civic", "Plata", "AT", "GNC", 5, date(2026, 1, 1), date(2026, 12, 31)),
    # id 4 — libre ahora, reserva pasada
    ("Nissan Versa", "Economico", "MT", "GNC", 5, date(2026, 1, 1), date(2026, 12, 31)),
    # id 5 — completamente libre, sin historial
    ("Chevrolet Cruze", "Plata", "AT", "GASOIL", 5, date(2026, 1, 1), date(2026, 12, 31)),
    # id 6 — en mantenimiento, disponible recién en 2027
    ("Volkswagen Golf", "Economico", "MT", "NAFTA", 5, date(2027, 1, 1), date(2027, 12, 31)),
]

# Reservations defined as (vehicle_name, customer_name, phone, start, end)
RESERVATIONS = [
    # Toyota Corolla — ocupado hoy (11/20 → 11/30)
    ("Toyota Corolla", "Juan Pérez", "+54 9 11 1111-0001", date(2026, 11, 20), date(2026, 11, 30)),
    # Ford Focus — libre hoy; reservado a partir del 5/12
    ("Ford Focus", "María García", "+54 9 11 2222-0002", date(2026, 12, 5), date(2026, 12, 10)),
    ("Ford Focus", "Pedro Ramírez", "+54 9 11 2222-0003", date(2026, 12, 20), date(2026, 12, 25)),
    # Honda Civic — reserva pasada + dos futuras con gap entre ellas
    ("Honda Civic", "Carlos López", "+54 9 11 3333-0004", date(2026, 11, 1), date(2026, 11, 10)),
    ("Honda Civic", "Ana Martínez", "+54 9 11 3333-0005", date(2026, 12, 1), date(2026, 12, 7)),
    ("Honda Civic", "Roberto Silva", "+54 9 11 3333-0006", date(2026, 12, 20), date(2026, 12, 28)),
    # Nissan Versa — libre ahora; reserva pasada ya cerrada
    (
        "Nissan Versa",
        "Laura Fernández",
        "+54 9 11 4444-0007",
        date(2026, 10, 15),
        date(2026, 11, 15),
    ),
]


def run(database_url: str) -> None:
    engine = create_engine(database_url)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    db = Session()

    # Insert segments
    segment_map = {}
    for s in SEGMENTS:
        obj = Segment(**s)
        db.add(obj)
        db.flush()
        segment_map[s["name"]] = obj

    # Insert vehicles and keep name→obj map
    vehicle_map = {}
    for vname, seg_name, trans, fuel, seats, avail_from, avail_to in VEHICLES:
        obj = Vehicle(
            name=vname,
            segment_id=segment_map[seg_name].id,
            transmission=trans,
            fuel_type=fuel,
            seats=seats,
            available_from=avail_from,
            available_to=avail_to,
        )
        db.add(obj)
        db.flush()
        vehicle_map[vname] = obj

    for vname, cname, phone, start, end in RESERVATIONS:
        db.add(
            Reservation(
                vehicle_id=vehicle_map[vname].id,
                customer_name=cname,
                customer_phone=phone,
                start_date=start,
                end_date=end,
            )
        )

    db.commit()
    db.close()

    print("Seed completado. Estado al 2026-11-26:\n")
    print("  Toyota Corolla  → OCUPADO  (reserva activa 11/20–11/30, Juan Pérez)")
    print("  Ford Focus      → LIBRE    (próxima reserva 12/05, María García)")
    print("  Honda Civic     → LIBRE    (reserva pasada; futuras 12/01 y 12/20)")
    print("  Nissan Versa    → LIBRE    (reserva pasada cerrada 11/15)")
    print("  Chevrolet Cruze → LIBRE    (sin reservas)")
    print("  Volkswagen Golf → NO DISP  (mantenimiento hasta 2027)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", default=settings.database_url, help="SQLAlchemy database URL")
    args = parser.parse_args()
    run(args.db)
