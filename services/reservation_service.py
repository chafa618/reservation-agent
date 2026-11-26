from typing import List, Optional
from datetime import date
from sqlalchemy.orm import Session
from models.database import Vehicle, Reservation


class ReservationService:
    def __init__(self, db: Session):
        self.db = db

    def get_all_vehicles(self) -> List[Vehicle]:
        return self.db.query(Vehicle).all()

    def get_vehicle_by_name(self, name: str) -> Optional[Vehicle]:
        return self.db.query(Vehicle).filter(
            Vehicle.name.ilike(f"%{name}%")
        ).first()

    def check_availability(self, vehicle_name: str, start_date: str, end_date: str) -> bool:
        vehicle = self.get_vehicle_by_name(vehicle_name)
        if not vehicle:
            return False

        try:
            start = date.fromisoformat(start_date)
            end = date.fromisoformat(end_date)
        except ValueError:
            raise ValueError(
                f"Formato de fecha inválido: '{start_date}' o '{end_date}'. Usá YYYY-MM-DD."
            )

        if start < vehicle.available_from or end > vehicle.available_to:
            return False

        overlap = self.db.query(Reservation).filter(
            Reservation.vehicle_id == vehicle.id,
            Reservation.start_date <= end,
            Reservation.end_date >= start,
        ).first()

        return overlap is None

    def create_reservation(
        self,
        vehicle_name: str,
        customer_name: str,
        customer_phone: str,
        start_date: str,
        end_date: str,
    ) -> Reservation:
        vehicle = self.get_vehicle_by_name(vehicle_name)
        if not vehicle:
            raise ValueError(f"Vehículo '{vehicle_name}' no encontrado")

        if not self.check_availability(vehicle_name, start_date, end_date):
            raise ValueError(f"El vehículo '{vehicle_name}' no está disponible en esas fechas")

        reservation = Reservation(
            vehicle_id=vehicle.id,
            customer_name=customer_name,
            customer_phone=customer_phone,
            start_date=date.fromisoformat(start_date),
            end_date=date.fromisoformat(end_date),
        )
        self.db.add(reservation)
        self.db.commit()
        self.db.refresh(reservation)
        return reservation

    def get_all_reservations(self) -> List[Reservation]:
        return self.db.query(Reservation).order_by(Reservation.start_date).all()
