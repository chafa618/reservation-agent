"""Rule-based mock agent for running the demo without an OpenAI key."""

import re

from services.reservation_service import ReservationService


class MockAgentExecutor:
    def __init__(self, service: ReservationService):
        self.service = service
        self._state = "idle"
        self._pending: dict = {}

    def invoke(self, inputs: dict) -> dict:
        return {"output": self._process(inputs["input"])}

    def _process(self, message: str) -> str:
        msg = message.lower().strip()

        if self._state == "confirm":
            if any(w in msg for w in ["sí", "si", "confirmar", "confirmo", "ok", "dale", "yes"]):
                return self._do_create_reservation()
            self._reset()
            return "Reserva cancelada. ¿En qué más puedo ayudarte?"

        if self._state == "awaiting_phone":
            self._pending["phone"] = message.strip()
            self._state = "confirm"
            p = self._pending
            return (
                f"Perfecto! Resumen de tu reserva:\n"
                f"  Vehículo: {p['vehicle_name']}\n"
                f"  Nombre: {p['customer_name']}\n"
                f"  Teléfono: {p['phone']}\n"
                f"  Desde: {p['start_date']}\n"
                f"  Hasta: {p['end_date']}\n"
                f"\n¿Confirmamos? (sí/no)"
            )

        if self._state == "awaiting_name":
            self._pending["customer_name"] = message.strip()
            self._state = "awaiting_phone"
            return "¿Y tu número de teléfono?"

        if self._state == "awaiting_end_date":
            end = self._parse_date(message)
            if not end:
                return "No entendí la fecha. Usá el formato AAAA-MM-DD (ejemplo: 2026-12-10)."
            self._pending["end_date"] = end
            self._state = "awaiting_name"
            return "¿Cuál es tu nombre completo?"

        if self._state == "awaiting_start_date":
            start = self._parse_date(message)
            if not start:
                return "No entendí la fecha. Usá el formato AAAA-MM-DD (ejemplo: 2026-12-01)."
            self._pending["start_date"] = start
            self._state = "awaiting_end_date"
            return "¿Hasta qué fecha necesitás el auto?"

        if self._state == "awaiting_vehicle":
            vehicle = self.service.get_vehicle_by_name(message.strip())
            if not vehicle:
                names = ", ".join(v.name for v in self.service.get_all_vehicles())
                return f"No encontré ese vehículo. Los disponibles son: {names}. ¿Cuál querés?"
            self._pending["vehicle_name"] = vehicle.name
            self._state = "awaiting_start_date"
            return (
                f"Perfecto, el {vehicle.name}. ¿Desde qué fecha lo necesitás? (formato AAAA-MM-DD)"
            )

        # Intent detection
        if any(
            w in msg
            for w in ["listar", "qué autos", "que autos", "flota", "catálogo", "catalogo", "tienen"]
        ):
            return self._list_vehicles()

        if any(w in msg for w in ["disponib"]):
            return self._check_availability_intent(message)

        if any(
            w in msg
            for w in ["reservar", "reserva", "alquilar", "quiero un auto", "necesito un auto"]
        ):
            self._state = "awaiting_vehicle"
            vehicles = self.service.get_all_vehicles()
            names = "\n".join(f"  - {v.name}" for v in vehicles)
            return f"¡Genial! ¿Qué auto querés reservar?\n{names}"

        return (
            "Hola! Puedo ayudarte con:\n"
            "  - Ver los autos disponibles (escribí 'listar autos')\n"
            "  - Verificar disponibilidad (escribí 'disponibilidad')\n"
            "  - Hacer una reserva (escribí 'quiero reservar')\n\n"
            "¿Qué necesitás?"
        )

    def _list_vehicles(self) -> str:
        vehicles = self.service.get_all_vehicles()
        if not vehicles:
            return "No tenemos vehículos disponibles en este momento."
        lines = [
            f"  - {v.name} (disponible del {v.available_from} al {v.available_to})"
            for v in vehicles
        ]
        return "Nuestra flota:\n" + "\n".join(lines)

    def _check_availability_intent(self, message: str) -> str:
        # Try partial name match via service (ilike)
        matched = None
        for word in message.split():
            if len(word) >= 4:
                v = self.service.get_vehicle_by_name(word)
                if v:
                    matched = v
                    break
        dates = re.findall(r"\d{4}-\d{2}-\d{2}", message)

        if matched and len(dates) >= 2:
            available = self.service.check_availability(matched.name, dates[0], dates[1])
            if available:
                return f"El {matched.name} está disponible del {dates[0]} al {dates[1]}. ¿Querés hacer una reserva?"
            return f"El {matched.name} no está disponible en esas fechas. Probá con otras fechas."

        if not matched:
            names = ", ".join(v.name for v in self.service.get_all_vehicles())
            return f"¿De qué auto querés saber la disponibilidad? Tenemos: {names}"

        return f"¿Para qué fechas querés verificar el {matched.name}? (formato: AAAA-MM-DD a AAAA-MM-DD)"

    def _do_create_reservation(self) -> str:
        p = self._pending
        try:
            reservation = self.service.create_reservation(
                vehicle_name=p["vehicle_name"],
                customer_name=p["customer_name"],
                customer_phone=p["phone"],
                start_date=p["start_date"],
                end_date=p["end_date"],
            )
            self._reset()
            return (
                f"¡Reserva confirmada! 🎉\n"
                f"  Número: #{reservation.id}\n"
                f"  Vehículo: {p['vehicle_name']}\n"
                f"  Cliente: {p['customer_name']}\n"
                f"  Fechas: {p['start_date']} al {p['end_date']}\n\n"
                f"¿Hay algo más en que pueda ayudarte?"
            )
        except ValueError as e:
            self._reset()
            return f"No se pudo confirmar la reserva: {str(e)}"

    def _parse_date(self, text: str) -> str | None:
        match = re.search(r"\d{4}-\d{2}-\d{2}", text)
        return match.group() if match else None

    def _reset(self) -> None:
        self._state = "idle"
        self._pending = {}
