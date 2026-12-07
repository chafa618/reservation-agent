from datetime import date

from sqlalchemy.orm import Session

from models.database import Reservation, Segment, Vehicle


class ReservationService:
    def __init__(self, db: Session):
        self.db = db

    def get_all_segments(self) -> list[Segment]:
        return self.db.query(Segment).all()

    def get_segment_by_id(self, segment_id: int) -> Segment | None:
        return self.db.query(Segment).filter(Segment.id == segment_id).first()

    def create_segment(
        self, name: str, price_per_day: int, description: str | None = None
    ) -> Segment:
        segment = Segment(name=name, price_per_day=price_per_day, description=description)
        self.db.add(segment)
        self.db.commit()
        self.db.refresh(segment)
        return segment

    def update_segment(
        self, segment_id: int, price_per_day: int, description: str | None = None
    ) -> Segment:
        segment = self.get_segment_by_id(segment_id)
        if not segment:
            raise ValueError(f"Segmento #{segment_id} no encontrado")
        segment.price_per_day = price_per_day
        if description is not None:
            segment.description = description
        self.db.commit()
        self.db.refresh(segment)
        return segment

    def delete_segment(self, segment_id: int) -> None:
        segment = self.get_segment_by_id(segment_id)
        if not segment:
            raise ValueError(f"Segmento #{segment_id} no encontrado")
        if segment.vehicles:
            raise ValueError(
                f"No se puede eliminar el segmento '{segment.name}': tiene vehículos asignados"
            )
        self.db.delete(segment)
        self.db.commit()

    def get_all_vehicles(self) -> list[Vehicle]:
        return self.db.query(Vehicle).all()

    def search_vehicles_by_filters(
        self,
        fuel_type: str | None = None,
        transmission: str | None = None,
    ) -> list[Vehicle]:
        query = self.db.query(Vehicle)
        if fuel_type:
            query = query.filter(Vehicle.fuel_type == fuel_type.upper())
        if transmission:
            query = query.filter(Vehicle.transmission == transmission.upper())
        return query.all()

    def get_vehicle_by_id(self, vehicle_id: int) -> Vehicle | None:
        return self.db.query(Vehicle).filter(Vehicle.id == vehicle_id).first()

    def get_vehicle_by_name(self, name: str) -> Vehicle | None:
        return self.db.query(Vehicle).filter(Vehicle.name.ilike(f"%{name}%")).first()

    def create_vehicle(
        self,
        name: str,
        segment_id: int,
        transmission: str,
        fuel_type: str,
        seats: int,
        available_from: date,
        available_to: date,
    ) -> Vehicle:
        if not self.get_segment_by_id(segment_id):
            raise ValueError(f"Segmento #{segment_id} no encontrado")
        vehicle = Vehicle(
            name=name,
            segment_id=segment_id,
            transmission=transmission,
            fuel_type=fuel_type,
            seats=seats,
            available_from=available_from,
            available_to=available_to,
        )
        self.db.add(vehicle)
        self.db.commit()
        self.db.refresh(vehicle)
        return vehicle

    def update_vehicle(self, vehicle_id: int, **kwargs) -> Vehicle:
        vehicle = self.get_vehicle_by_id(vehicle_id)
        if not vehicle:
            raise ValueError(f"Vehículo #{vehicle_id} no encontrado")
        if "segment_id" in kwargs and not self.get_segment_by_id(kwargs["segment_id"]):
            raise ValueError(f"Segmento #{kwargs['segment_id']} no encontrado")
        for key, value in kwargs.items():
            if value is not None:
                setattr(vehicle, key, value)
        self.db.commit()
        self.db.refresh(vehicle)
        return vehicle

    def delete_vehicle(self, vehicle_id: int) -> None:
        vehicle = self.get_vehicle_by_id(vehicle_id)
        if not vehicle:
            raise ValueError(f"Vehículo #{vehicle_id} no encontrado")
        if vehicle.reservations:
            raise ValueError(f"No se puede eliminar '{vehicle.name}': tiene reservas asociadas")
        self.db.delete(vehicle)
        self.db.commit()

    def check_availability(self, vehicle_id: int, start_date: str, end_date: str) -> bool:
        vehicle = self.get_vehicle_by_id(vehicle_id)
        if not vehicle:
            return False

        try:
            start = date.fromisoformat(start_date)
            end = date.fromisoformat(end_date)
        except ValueError as e:
            raise ValueError(
                f"Formato de fecha inválido: '{start_date}' o '{end_date}'. Usá YYYY-MM-DD."
            ) from e

        if start < vehicle.available_from or end > vehicle.available_to:
            return False

        overlap = (
            self.db.query(Reservation)
            .filter(
                Reservation.vehicle_id == vehicle.id,
                Reservation.start_date <= end,
                Reservation.end_date >= start,
            )
            .first()
        )

        return overlap is None

    def create_reservation(
        self,
        vehicle_id: int,
        customer_name: str,
        customer_phone: str,
        start_date: str,
        end_date: str,
    ) -> Reservation:
        vehicle = self.get_vehicle_by_id(vehicle_id)
        if not vehicle:
            raise ValueError(f"Vehículo #{vehicle_id} no encontrado")

        if not self.check_availability(vehicle_id, start_date, end_date):
            raise ValueError(f"El vehículo '{vehicle.name}' no está disponible en esas fechas")

        start = date.fromisoformat(start_date)
        end = date.fromisoformat(end_date)
        days = (end - start).days
        price_per_day = vehicle.segment.price_per_day

        reservation = Reservation(
            vehicle_id=vehicle.id,
            customer_name=customer_name,
            customer_phone=customer_phone,
            start_date=start,
            end_date=end,
            price_per_day=price_per_day,
            total_price=days * price_per_day,
        )
        self.db.add(reservation)
        self.db.commit()
        self.db.refresh(reservation)
        return reservation

    def get_all_reservations(self) -> list[Reservation]:
        return self.db.query(Reservation).order_by(Reservation.start_date).all()
