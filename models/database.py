from datetime import datetime

from sqlalchemy import Column, Date, DateTime, Enum, ForeignKey, Integer, String, create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, sessionmaker

Base = declarative_base()

# Populated by init_db() at startup; routers import get_db from here
SessionLocal: sessionmaker | None = None


def init_db(database_url: str) -> None:
    global SessionLocal
    engine = create_engine(database_url)
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class Segment(Base):
    __tablename__ = "segments"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, unique=True)
    price_per_day = Column(Integer, nullable=False)
    description = Column(String, nullable=True)

    vehicles = relationship("Vehicle", back_populates="segment")


class Vehicle(Base):
    __tablename__ = "vehicles"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, index=True)
    segment_id = Column(Integer, ForeignKey("segments.id"), nullable=False)
    transmission = Column(Enum("AT", "MT", name="transmission_type"), nullable=False)
    fuel_type = Column(Enum("GNC", "NAFTA", "GASOIL", name="fuel_type"), nullable=False)
    seats = Column(Integer, nullable=False)
    available_from = Column(Date, nullable=False)
    available_to = Column(Date, nullable=False)

    segment = relationship("Segment", back_populates="vehicles")
    reservations = relationship("Reservation", back_populates="vehicle")


class Reservation(Base):
    __tablename__ = "reservations"

    id = Column(Integer, primary_key=True, index=True)
    vehicle_id = Column(Integer, ForeignKey("vehicles.id"))
    customer_name = Column(String)
    customer_phone = Column(String)
    start_date = Column(Date)
    end_date = Column(Date)
    price_per_day = Column(Integer, nullable=True)
    total_price = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    vehicle = relationship("Vehicle", back_populates="reservations")
