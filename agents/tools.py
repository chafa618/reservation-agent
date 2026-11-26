from typing import List
from langchain.tools import tool
from services.reservation_service import ReservationService


def create_tools(service: ReservationService) -> List:
    @tool
    def list_vehicles() -> str:
        """Lista todos los vehículos disponibles para reservar."""
        vehicles = service.get_all_vehicles()
        if not vehicles:
            return "No hay vehículos disponibles en este momento."
        lines = [
            f"- {v.name} | {v.segment.name} | {v.transmission} | {v.fuel_type} | {v.seats} asientos "
            f"| ${v.segment.price_per_day}/día "
            f"(disponible del {v.available_from} al {v.available_to})"
            for v in vehicles
        ]
        return "Vehículos disponibles:\n" + "\n".join(lines)

    @tool
    def check_availability(vehicle_name: str, start_date: str, end_date: str) -> str:
        """Verifica si un vehículo está disponible en las fechas dadas.

        Args:
            vehicle_name: Nombre del vehículo a verificar
            start_date: Fecha de inicio en formato YYYY-MM-DD
            end_date: Fecha de fin en formato YYYY-MM-DD
        """
        from datetime import date as _date
        vehicle = service.get_vehicle_by_name(vehicle_name)
        if not vehicle:
            all_vehicles = service.get_all_vehicles()
            names = ", ".join(v.name for v in all_vehicles)
            return f"No se encontró el vehículo '{vehicle_name}'. Vehículos disponibles: {names}"
        try:
            available = service.check_availability(vehicle.name, start_date, end_date)
        except Exception as e:
            return f"Error al verificar disponibilidad: {str(e)}"
        if available:
            days = (_date.fromisoformat(end_date) - _date.fromisoformat(start_date)).days
            total = days * vehicle.segment.price_per_day
            return (
                f"El {vehicle.name} está disponible del {start_date} al {end_date}. "
                f"Precio: ${vehicle.segment.price_per_day:,}/día × {days} días = ${total:,} total."
            )
        return f"El {vehicle.name} no está disponible en esas fechas."

    @tool
    def create_reservation(
        vehicle_name: str,
        customer_name: str,
        customer_phone: str,
        start_date: str,
        end_date: str,
    ) -> str:
        """Crea una reserva para el cliente.

        Args:
            vehicle_name: Nombre del vehículo a reservar
            customer_name: Nombre completo del cliente
            customer_phone: Teléfono del cliente
            start_date: Fecha de inicio en formato YYYY-MM-DD
            end_date: Fecha de fin en formato YYYY-MM-DD
        """
        from datetime import date as _date
        vehicle = service.get_vehicle_by_name(vehicle_name)
        price_line = ""
        if vehicle:
            days = (_date.fromisoformat(end_date) - _date.fromisoformat(start_date)).days
            total = days * vehicle.segment.price_per_day
            price_line = f"\n  Total: ${total:,} ({days} días × ${vehicle.segment.price_per_day:,}/día)"
        try:
            reservation = service.create_reservation(
                vehicle_name=vehicle_name,
                customer_name=customer_name,
                customer_phone=customer_phone,
                start_date=start_date,
                end_date=end_date,
            )
            return (
                f"¡Reserva confirmada!\n"
                f"  Número: #{reservation.id}\n"
                f"  Vehículo: {vehicle_name}\n"
                f"  Cliente: {customer_name}\n"
                f"  Teléfono: {customer_phone}\n"
                f"  Fechas: {start_date} al {end_date}"
                f"{price_line}"
            )
        except ValueError as e:
            return f"No se pudo crear la reserva: {str(e)}"

    return [list_vehicles, check_availability, create_reservation]
