from typing import Literal

from langchain.tools import tool

from services.reservation_service import ReservationService


def _vehicle_to_dict(v) -> dict:
    return {
        "id": v.id,
        "name": v.name,
        "segment": v.segment.name,
        "transmission": v.transmission,
        "fuel_type": v.fuel_type,
        "seats": v.seats,
        "price_per_day": v.segment.price_per_day,
        "available_from": str(v.available_from),
        "available_to": str(v.available_to),
    }


def _format_vehicle_line(v) -> str:
    return (
        f"- [{v['id']}] {v['name']} | {v['segment']} | {v['transmission']} | {v['fuel_type']} "
        f"| {v['seats']} asientos | ${v['price_per_day']:,}/día "
        f"(disponible del {v['available_from']} al {v['available_to']})"
    )


def create_tools(service: ReservationService) -> list:

    @tool
    def list_vehicles() -> dict:
        """Lista todos los vehículos disponibles para reservar, sin ningún filtro.

        Usá esta tool cuando el usuario quiere ver el catálogo completo sin mencionar
        preferencias de combustible o transmisión — por ejemplo: "qué autos tienen",
        "mostrame todos los vehículos", "qué opciones hay".

        NO usés esta tool si el usuario menciona combustible (GNC, nafta, gasoil) o
        tipo de caja (automática, manual) — en ese caso usá search_vehicles.

        La respuesta incluye el campo `id` de cada vehículo. Usá ese id al llamar
        check_availability o create_reservation.

        Nivel de operación: 1 (lectura, sin confirmación requerida).
        """
        vehicles = service.get_all_vehicles()
        if not vehicles:
            return {
                "status": "error",
                "error": {
                    "code": "NO_VEHICLES_AVAILABLE",
                    "message": "No hay vehículos cargados en el sistema.",
                    "remediation": "Contactá al administrador para agregar vehículos al catálogo.",
                },
            }
        data = [_vehicle_to_dict(v) for v in vehicles]
        lines = [_format_vehicle_line(v) for v in data]
        return {
            "status": "ok",
            "data": {
                "vehicles": data,
                "total": len(data),
            },
            "formatted": "Vehículos disponibles:\n" + "\n".join(lines),
            "available_actions": [
                {
                    "tool": "search_vehicles",
                    "reason": "Filtrar por combustible o tipo de caja",
                    "params": {},
                },
                {
                    "tool": "check_availability",
                    "reason": "Verificar si un vehículo está libre en fechas específicas",
                    "params": {"vehicle_id": "<id del vehículo>"},
                },
            ],
        }

    @tool
    def search_vehicles(
        fuel_type: Literal["GNC", "NAFTA", "GASOIL"] | None = None,
        transmission: Literal["AT", "MT"] | None = None,
    ) -> dict:
        """Busca vehículos disponibles filtrando por combustible y/o tipo de transmisión.

        Usá esta tool cuando el usuario menciona preferencias específicas, por ejemplo:
        "quiero algo a GNC", "necesito caja automática", "tienen nafta con manual",
        "buscame un auto AT a gasoil".

        NO usés esta tool si el usuario no menciona ningún criterio (usá list_vehicles).
        NO usés esta tool para ver si un vehículo específico está libre en fechas
        concretas (usá check_availability).

        La respuesta incluye el campo `id` de cada vehículo. Usá ese id al llamar
        check_availability o create_reservation.

        Args:
            fuel_type: Tipo de combustible. Valores: "GNC", "NAFTA", "GASOIL".
                       Omitir si el usuario no mencionó preferencia de combustible.
            transmission: Tipo de caja. "AT" = automática, "MT" = manual.
                          Omitir si el usuario no mencionó preferencia de transmisión.

        Nivel de operación: 1 (lectura, sin confirmación requerida).
        """
        vehicles = service.search_vehicles_by_filters(
            fuel_type=fuel_type,
            transmission=transmission,
        )

        filters_applied = {
            k: v for k, v in {"fuel_type": fuel_type, "transmission": transmission}.items() if v
        }
        filter_desc = (
            " + ".join(f"{k}={v}" for k, v in filters_applied.items())
            if filters_applied
            else "ninguno"
        )

        if not vehicles:
            all_vehicles = service.get_all_vehicles()
            available_fuels = sorted({v.fuel_type for v in all_vehicles})
            available_transmissions = sorted({v.transmission for v in all_vehicles})
            return {
                "status": "error",
                "error": {
                    "code": "NO_VEHICLES_MATCH_FILTERS",
                    "message": f"No se encontraron vehículos con los filtros: {filter_desc}.",
                    "remediation": (
                        "Intentá con menos filtros o usá list_vehicles para ver el catálogo completo."
                    ),
                    "details": {
                        "fuel_types_in_catalog": available_fuels,
                        "transmissions_in_catalog": available_transmissions,
                    },
                    "suggestions": [
                        {
                            "tool": "list_vehicles",
                            "reason": "Ver todos los vehículos sin filtros",
                            "params": {},
                        }
                    ],
                },
            }

        data = [_vehicle_to_dict(v) for v in vehicles]
        lines = [_format_vehicle_line(v) for v in data]

        label_parts = []
        if fuel_type:
            label_parts.append(fuel_type)
        if transmission:
            label_parts.append("AT" if transmission == "AT" else "manual")
        label = " y ".join(label_parts) if label_parts else "sin filtros"

        return {
            "status": "ok",
            "data": {
                "vehicles": data,
                "total": len(data),
                "filters_applied": filters_applied,
            },
            "formatted": (f"Encontré {len(data)} vehículo(s) {label}:\n" + "\n".join(lines)),
            "available_actions": [
                {
                    "tool": "check_availability",
                    "reason": "Verificar si un vehículo está libre en las fechas que el cliente necesita",
                    "params": {"vehicle_id": "<id del vehículo>"},
                }
            ],
        }

    @tool
    def check_availability(vehicle_id: int, start_date: str, end_date: str) -> dict:
        """Verifica si un vehículo específico está disponible en un rango de fechas.

        Usá esta tool cuando el usuario ya eligió un vehículo y quiere saber si está
        libre — por ejemplo: "está disponible el Corolla del 10 al 15 de enero?",
        "puedo reservar el Sandero la semana que viene?".

        NO usés esta tool para explorar el catálogo (usá list_vehicles o search_vehicles).

        Args:
            vehicle_id: ID numérico del vehículo, obtenido de list_vehicles o search_vehicles.
            start_date: Fecha de inicio en formato YYYY-MM-DD.
            end_date: Fecha de fin en formato YYYY-MM-DD.

        Nivel de operación: 1 (lectura, sin confirmación requerida).
        """
        from datetime import date as _date

        vehicle = service.get_vehicle_by_id(vehicle_id)
        if not vehicle:
            all_vehicles = service.get_all_vehicles()
            return {
                "status": "error",
                "error": {
                    "code": "VEHICLE_NOT_FOUND",
                    "message": f"No se encontró el vehículo con id={vehicle_id}.",
                    "remediation": "Usá list_vehicles o search_vehicles para obtener IDs válidos.",
                    "details": {
                        "available_vehicle_ids": [v.id for v in all_vehicles],
                    },
                    "suggestions": [
                        {"tool": "list_vehicles", "reason": "Ver todos los vehículos", "params": {}}
                    ],
                },
            }

        try:
            available = service.check_availability(vehicle_id, start_date, end_date)
        except ValueError as e:
            return {
                "status": "error",
                "error": {
                    "code": "INVALID_DATE_FORMAT",
                    "message": str(e),
                    "remediation": "Usá el formato YYYY-MM-DD, por ejemplo 2027-01-15.",
                },
            }

        if available:
            days = (_date.fromisoformat(end_date) - _date.fromisoformat(start_date)).days
            total = days * vehicle.segment.price_per_day
            return {
                "status": "ok",
                "data": {
                    "vehicle_id": vehicle.id,
                    "vehicle_name": vehicle.name,
                    "available": True,
                    "start_date": start_date,
                    "end_date": end_date,
                    "days": days,
                    "price_per_day": vehicle.segment.price_per_day,
                    "total_price": total,
                },
                "formatted": (
                    f"El {vehicle.name} está disponible del {start_date} al {end_date}. "
                    f"Precio: ${vehicle.segment.price_per_day:,}/día × {days} días = ${total:,} total."
                ),
                "available_actions": [
                    {
                        "tool": "create_reservation",
                        "reason": "Confirmar la reserva para estas fechas",
                        "params": {
                            "vehicle_id": vehicle.id,
                            "start_date": start_date,
                            "end_date": end_date,
                        },
                    }
                ],
            }

        return {
            "status": "ok",
            "data": {
                "vehicle_id": vehicle.id,
                "vehicle_name": vehicle.name,
                "available": False,
                "start_date": start_date,
                "end_date": end_date,
            },
            "formatted": f"El {vehicle.name} no está disponible del {start_date} al {end_date}.",
            "available_actions": [
                {
                    "tool": "search_vehicles",
                    "reason": "Buscar otros vehículos con filtros similares",
                    "params": {
                        "fuel_type": vehicle.fuel_type,
                        "transmission": vehicle.transmission,
                    },
                }
            ],
        }

    @tool
    def create_reservation(
        vehicle_id: int,
        customer_name: str,
        customer_phone: str,
        start_date: str,
        end_date: str,
    ) -> dict:
        """Crea una reserva confirmada para el cliente.

        Usá esta tool solo cuando el cliente haya indicado claramente que quiere
        confirmar la reserva y hayas recogido su nombre, teléfono y fechas.

        NO usés esta tool para explorar disponibilidad (usá check_availability primero).

        Args:
            vehicle_id: ID numérico del vehículo, obtenido de list_vehicles, search_vehicles
                        o check_availability.
            customer_name: Nombre completo del cliente.
            customer_phone: Teléfono de contacto del cliente.
            start_date: Fecha de inicio en formato YYYY-MM-DD.
            end_date: Fecha de fin en formato YYYY-MM-DD.

        Nivel de operación: 2 (creación, sin confirmación requerida).
        """
        from datetime import date as _date

        vehicle = service.get_vehicle_by_id(vehicle_id)
        try:
            reservation = service.create_reservation(
                vehicle_id=vehicle_id,
                customer_name=customer_name,
                customer_phone=customer_phone,
                start_date=start_date,
                end_date=end_date,
            )
            days = (_date.fromisoformat(end_date) - _date.fromisoformat(start_date)).days
            total = days * vehicle.segment.price_per_day if vehicle else 0
            return {
                "status": "ok",
                "data": {
                    "reservation_id": reservation.id,
                    "vehicle_id": vehicle_id,
                    "vehicle_name": vehicle.name if vehicle else str(vehicle_id),
                    "customer_name": customer_name,
                    "customer_phone": customer_phone,
                    "start_date": start_date,
                    "end_date": end_date,
                    "days": days,
                    "total_price": total,
                },
                "formatted": (
                    f"¡Reserva confirmada!\n"
                    f"  Número: #{reservation.id}\n"
                    f"  Vehículo: {vehicle.name if vehicle else vehicle_id}\n"
                    f"  Cliente: {customer_name} | Tel: {customer_phone}\n"
                    f"  Fechas: {start_date} al {end_date}\n"
                    f"  Total: ${total:,} ({days} días × ${vehicle.segment.price_per_day:,}/día)"
                    if vehicle
                    else f"¡Reserva confirmada! Número: #{reservation.id}"
                ),
            }
        except ValueError as e:
            return {
                "status": "error",
                "error": {
                    "code": "RESERVATION_FAILED",
                    "message": str(e),
                    "remediation": "Verificá que el vehículo exista y esté disponible en esas fechas.",
                    "suggestions": [
                        {
                            "tool": "check_availability",
                            "reason": "Verificar disponibilidad antes de reservar",
                            "params": {
                                "vehicle_id": vehicle_id,
                                "start_date": start_date,
                                "end_date": end_date,
                            },
                        }
                    ],
                },
            }

    return [list_vehicles, search_vehicles, check_availability, create_reservation]
