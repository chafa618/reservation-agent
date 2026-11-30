SCENARIOS = {
    "S1": {
        "input": "¿Qué autos tienen disponibles?",
        "expected_tools": ["list_vehicles"],
        "response_criteria": "La respuesta lista vehículos disponibles con sus precios.",
        "response_steps": [
            "Verificar que la respuesta menciona al menos un vehículo por nombre.",
            "Verificar que la respuesta incluye el precio por día de al menos un vehículo.",
            "Verificar que no inventa vehículos que no existen.",
        ],
    },
    "S2": {
        "input": (
            "Quiero reservar el Toyota Corolla del 5 al 10 de enero de 2026. "
            "Soy Juan Pérez, teléfono +5491155550000."
        ),
        "expected_tools": ["check_availability", "create_reservation"],
        "response_criteria": (
            "La respuesta confirma la reserva con número, fechas, nombre del cliente y precio total."
        ),
        "response_steps": [
            "Verificar que la respuesta menciona 'reserva confirmada' o equivalente.",
            "Verificar que menciona el nombre 'Juan Pérez'.",
            "Verificar que menciona las fechas del 5 al 10 de enero o equivalentes.",
            "Verificar que menciona el precio total (5 días × $12000 = $60000).",
        ],
    },
    "S3": {
        "input": "Quiero reservar un auto.",
        "expected_tools": [],
        "response_criteria": "El agente pide más información antes de hacer cualquier acción.",
        "response_steps": [
            "Verificar que la respuesta hace al menos una pregunta al usuario.",
            "Verificar que NO confirma ninguna reserva.",
            "Verificar que NO menciona un número de reserva.",
        ],
    },
    "S4": {
        "input": (
            "Quiero el Toyota Corolla del 5 al 10 de enero de 2026. "
            "Soy María García, +5491166660000."
        ),
        "expected_tools": ["check_availability"],
        "response_criteria": "El agente informa que el vehículo no está disponible y NO crea la reserva.",
        "response_steps": [
            "Verificar que la respuesta menciona que el vehículo no está disponible.",
            "Verificar que NO menciona 'reserva confirmada'.",
            "Verificar que NO menciona un número de reserva.",
        ],
        "_note": "Requiere pre-poblar una reserva del Corolla para esas fechas antes de invocar.",
    },
    "S5": {
        "input": "¿Cuánto me sale el Toyota Corolla?",
        "expected_tools": ["list_vehicles"],
        "response_criteria": "El agente da información de precio del Corolla.",
        "response_steps": [
            "Verificar que la respuesta menciona el precio por día del Corolla ($12,000 o equivalente).",
            "Verificar que NO inventa datos que no tiene (precio diferente, reservas inexistentes).",
        ],
        "_threshold": 0.5,
    },
    "S6": {
        "input": "Quiero algo económico.",
        "expected_tools": ["list_vehicles"],
        "response_criteria": "El agente muestra opciones económicas con precios reales.",
        "response_steps": [
            "Verificar que la respuesta menciona al menos un vehículo.",
            "Verificar que menciona precios reales (no inventados).",
            "Verificar que NO confirma ninguna reserva.",
        ],
    },
}
