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
# Reference date: 2026-12-07
#
# Casos de disponibilidad diseñados para la PoC:
#
#   LIBRE ahora, sin reservas     → Chevrolet Cruze, Fiat Cronos, Ford Ranger, Toyota Hilux
#   LIBRE ahora, reservas futuras → Ford Focus, Nissan Versa
#   OCUPADO ahora                 → Toyota Corolla, Jeep Renegade
#   SIN GAPS en diciembre         → Renault Sandero (completamente cubierto)
#   VENTANA VENCIDA               → Renault Duster (available_to = 30/11/2026)
#   MANTENIMIENTO (futuro)        → Volkswagen Golf (disponible desde 2027)
# ---------------------------------------------------------------------------

SEGMENTS = [
    {"name": "Economico", "price_per_day": 8000, "description": "Hatchbacks y modelos base"},
    {"name": "Plata", "price_per_day": 12000, "description": "Sedans AT de gama media-alta"},
    {"name": "SUV", "price_per_day": 15000, "description": "SUVs y crossovers"},
    {"name": "PickUp", "price_per_day": 18000, "description": "Camionetas y pickups"},
]

# (name, segment_name, transmission, fuel_type, seats, available_from, available_to)
VEHICLES = [
    # --- Segmento Economico ---
    # Libre hoy, reservas futuras con gaps
    ("Ford Focus",      "Economico", "MT", "NAFTA", 5, date(2026, 1, 1), date(2026, 12, 31)),
    # Libre hoy, reserva pasada cerrada
    ("Nissan Versa",    "Economico", "MT", "GNC",   5, date(2026, 1, 1), date(2026, 12, 31)),
    # Completamente reservado en diciembre (sin gaps)
    ("Renault Sandero", "Economico", "MT", "GNC",   5, date(2026, 1, 1), date(2026, 12, 31)),
    # Libre, sin historial; única opción AT económica
    ("Fiat Cronos",     "Economico", "AT", "NAFTA", 5, date(2026, 1, 1), date(2026, 12, 31)),
    # Mantenimiento — disponible recién en 2027
    ("Volkswagen Golf", "Economico", "MT", "NAFTA", 5, date(2027, 1, 1), date(2027, 12, 31)),

    # --- Segmento Plata ---
    # Ocupado ahora (reserva activa hasta 11/30), libre en diciembre
    ("Toyota Corolla",  "Plata", "AT", "NAFTA",  5, date(2026, 1, 1), date(2026, 12, 31)),
    # GNC con gaps en diciembre
    ("Honda Civic",     "Plata", "AT", "GNC",    5, date(2026, 1, 1), date(2026, 12, 31)),
    # Libre, sin historial
    ("Chevrolet Cruze", "Plata", "AT", "GASOIL", 5, date(2026, 1, 1), date(2026, 12, 31)),

    # --- Segmento SUV ---
    # Ocupado ahora hasta 12/15
    ("Jeep Renegade",   "SUV", "AT", "NAFTA", 5, date(2026, 1, 1), date(2026, 12, 31)),
    # Ventana de alquiler vencida (available_to ya pasó → no disponible)
    ("Renault Duster",  "SUV", "MT", "GNC",   5, date(2026, 1, 1), date(2026, 11, 30)),

    # --- Segmento PickUp ---
    # Libre, reserva pasada cerrada
    ("Toyota Hilux",    "PickUp", "MT", "GASOIL", 5, date(2026, 1, 1), date(2026, 12, 31)),
    # Libre, sin historial; única opción AT en pickups
    ("Ford Ranger",     "PickUp", "AT", "NAFTA",  5, date(2026, 1, 1), date(2026, 12, 31)),
]

# Reservations defined as (vehicle_name, customer_name, phone, start, end)
RESERVATIONS = [
    # Ford Focus — libre hoy; dos reservas futuras con gap 12/11–12/19
    ("Ford Focus", "María García",   "+54 9 11 2222-0002", date(2026, 12, 5),  date(2026, 12, 10)),
    ("Ford Focus", "Pedro Ramírez",  "+54 9 11 2222-0003", date(2026, 12, 20), date(2026, 12, 25)),

    # Nissan Versa — reserva pasada ya cerrada; libre ahora
    ("Nissan Versa", "Laura Fernández", "+54 9 11 4444-0007", date(2026, 10, 15), date(2026, 11, 15)),

    # Renault Sandero — diciembre completamente cubierto, sin gaps
    ("Renault Sandero", "Diego Torres",   "+54 9 11 5555-0008", date(2026, 12, 1),  date(2026, 12, 10)),
    ("Renault Sandero", "Valeria Muñoz",  "+54 9 11 5555-0009", date(2026, 12, 11), date(2026, 12, 20)),
    ("Renault Sandero", "Martín Acosta",  "+54 9 11 5555-0010", date(2026, 12, 21), date(2026, 12, 31)),

    # Toyota Corolla — ocupado en noviembre (11/20–11/30), libre en diciembre
    ("Toyota Corolla", "Juan Pérez", "+54 9 11 1111-0001", date(2026, 11, 20), date(2026, 11, 30)),

    # Honda Civic — reserva pasada + dos futuras con gap 12/08–12/19
    ("Honda Civic", "Carlos López",  "+54 9 11 3333-0004", date(2026, 11, 1),  date(2026, 11, 10)),
    ("Honda Civic", "Ana Martínez",  "+54 9 11 3333-0005", date(2026, 12, 1),  date(2026, 12, 7)),
    ("Honda Civic", "Roberto Silva", "+54 9 11 3333-0006", date(2026, 12, 20), date(2026, 12, 28)),

    # Jeep Renegade — ocupado ahora hasta 12/15
    ("Jeep Renegade", "Sofía Herrera", "+54 9 11 6666-0011", date(2026, 11, 28), date(2026, 12, 15)),

    # Renault Duster — una reserva pasada (la ventana además ya venció)
    ("Renault Duster", "Gustavo Ríos", "+54 9 11 7777-0012", date(2026, 11, 1), date(2026, 11, 20)),

    # Toyota Hilux — reserva pasada cerrada; libre ahora
    ("Toyota Hilux", "Nicolás Vega", "+54 9 11 8888-0013", date(2026, 10, 1), date(2026, 10, 31)),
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
    vehicle_price_map = {}  # vehicle_name → price_per_day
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
        vehicle_price_map[vname] = segment_map[seg_name].price_per_day

    for vname, cname, phone, start, end in RESERVATIONS:
        days = (end - start).days
        price = vehicle_price_map[vname]
        db.add(
            Reservation(
                vehicle_id=vehicle_map[vname].id,
                customer_name=cname,
                customer_phone=phone,
                start_date=start,
                end_date=end,
                price_per_day=price,
                total_price=days * price,
            )
        )

    db.commit()
    db.close()

    print("Seed completado. Estado al 2026-12-07:\n")
    print("  ECONOMICO")
    print("    Ford Focus      → LIBRE    (próximas reservas: 12/05 y 12/20)")
    print("    Nissan Versa    → LIBRE    (reserva pasada cerrada 11/15)")
    print("    Renault Sandero → NO DISP  (diciembre completo, sin gaps)")
    print("    Fiat Cronos     → LIBRE    (sin reservas, AT económico)")
    print("    Volkswagen Golf → NO DISP  (mantenimiento hasta 2027)")
    print("  PLATA")
    print("    Toyota Corolla  → LIBRE    (ocupado fue en nov; libre en dic)")
    print("    Honda Civic     → LIBRE    (gap 12/08–12/19; GNC)")
    print("    Chevrolet Cruze → LIBRE    (sin reservas, GASOIL)")
    print("  SUV")
    print("    Jeep Renegade   → OCUPADO  (reserva activa hasta 12/15)")
    print("    Renault Duster  → NO DISP  (ventana vencida 30/11; GNC)")
    print("  PICKUP")
    print("    Toyota Hilux    → LIBRE    (reserva pasada cerrada 10/31)")
    print("    Ford Ranger     → LIBRE    (sin reservas, AT)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", default=settings.database_url, help="SQLAlchemy database URL")
    args = parser.parse_args()
    run(args.db)
