"""Populate the DB with realistic demo data.

Run:  uv run python seed_data.py [--db PATH]

Drops and recreates all data each time so the state is always predictable.
"""
import argparse
from datetime import date
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from config import settings
from models.database import Base, Vehicle, Reservation

# ---------------------------------------------------------------------------
# Reference date: 2026-11-26
# ---------------------------------------------------------------------------

VEHICLES = [
    # id 1 — ocupado ahora
    {
        "name": "Toyota Corolla",
        "segment": "sedan",
        "transmission": "AT",
        "fuel_type": "NAFTA",
        "seats": 5,
        "available_from": date(2026, 1, 1),
        "available_to": date(2026, 12, 31),
    },
    # id 2 — libre hoy, reserva futura
    {
        "name": "Ford Focus",
        "segment": "hatchback",
        "transmission": "MT",
        "fuel_type": "NAFTA",
        "seats": 5,
        "available_from": date(2026, 1, 1),
        "available_to": date(2026, 12, 31),
    },
    # id 3 — múltiples reservas con gaps
    {
        "name": "Honda Civic",
        "segment": "sedan",
        "transmission": "AT",
        "fuel_type": "GNC",
        "seats": 5,
        "available_from": date(2026, 1, 1),
        "available_to": date(2026, 12, 31),
    },
    # id 4 — libre ahora, reserva pasada
    {
        "name": "Nissan Versa",
        "segment": "económico",
        "transmission": "MT",
        "fuel_type": "GNC",
        "seats": 5,
        "available_from": date(2026, 1, 1),
        "available_to": date(2026, 12, 31),
    },
    # id 5 — completamente libre, sin historial
    {
        "name": "Chevrolet Cruze",
        "segment": "sedan",
        "transmission": "AT",
        "fuel_type": "GASOIL",
        "seats": 5,
        "available_from": date(2026, 1, 1),
        "available_to": date(2026, 12, 31),
    },
    # id 6 — en mantenimiento, disponible recién en 2027
    {
        "name": "Volkswagen Golf",
        "segment": "hatchback",
        "transmission": "MT",
        "fuel_type": "NAFTA",
        "seats": 5,
        "available_from": date(2027, 1, 1),
        "available_to": date(2027, 12, 31),
    },
]

# Reservations defined as (vehicle_name, customer_name, phone, start, end)
RESERVATIONS = [
    # Toyota Corolla — ocupado hoy (11/20 → 11/30)
    ("Toyota Corolla", "Juan Pérez",      "+54 9 11 1111-0001", date(2026, 11, 20), date(2026, 11, 30)),

    # Ford Focus — libre hoy; reservado a partir del 5/12
    ("Ford Focus",     "María García",    "+54 9 11 2222-0002", date(2026, 12,  5), date(2026, 12, 10)),
    ("Ford Focus",     "Pedro Ramírez",   "+54 9 11 2222-0003", date(2026, 12, 20), date(2026, 12, 25)),

    # Honda Civic — reserva pasada + dos futuras con gap entre ellas
    ("Honda Civic",    "Carlos López",    "+54 9 11 3333-0004", date(2026, 11,  1), date(2026, 11, 10)),
    ("Honda Civic",    "Ana Martínez",    "+54 9 11 3333-0005", date(2026, 12,  1), date(2026, 12,  7)),
    ("Honda Civic",    "Roberto Silva",   "+54 9 11 3333-0006", date(2026, 12, 20), date(2026, 12, 28)),

    # Nissan Versa — libre ahora; reserva pasada ya cerrada
    ("Nissan Versa",   "Laura Fernández", "+54 9 11 4444-0007", date(2026, 10, 15), date(2026, 11, 15)),
]


def run(database_url: str) -> None:
    engine = create_engine(database_url)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    db = Session()

    # Insert vehicles and keep name→obj map
    vehicle_map = {}
    for v in VEHICLES:
        obj = Vehicle(**v)
        db.add(obj)
        db.flush()  # populate obj.id
        vehicle_map[v["name"]] = obj

    for (vname, cname, phone, start, end) in RESERVATIONS:
        db.add(Reservation(
            vehicle_id=vehicle_map[vname].id,
            customer_name=cname,
            customer_phone=phone,
            start_date=start,
            end_date=end,
        ))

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
