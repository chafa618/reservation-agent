# Reservation Agent

Telegram bot para alquiler de autos con un agente conversacional en español, construido con LangChain y OpenAI.

## Qué hace

- Entiende lenguaje natural para consultar disponibilidad y hacer reservas
- Mantiene conversaciones multi-turno por usuario (memoria por sesión)
- Muestra precio total al verificar disponibilidad y al confirmar reservas
- Panel de admin web para gestionar vehículos, segmentos y ver reservas en tiempo real

## Stack

| Capa | Tecnología |
|------|-----------|
| Bot | python-telegram-bot 20.3 |
| Agente | LangChain 0.1 + OpenAI gpt-4o-mini |
| API | FastAPI + Uvicorn |
| DB | SQLAlchemy + SQLite (o PostgreSQL) |
| Linter | Ruff |
| Deps | uv |
| Tests | Pytest |

## Estructura

```
reservation-agent/
├── agents/
│   ├── reservation_agent.py   # AgentSessionManager (multi-turn por usuario)
│   ├── tools.py               # Herramientas LangChain (list, check, create)
│   └── mock_agent.py          # Agente rule-based para tests sin LLM
├── services/
│   └── reservation_service.py # Lógica de negocio (vehículos, segmentos, reservas)
├── models/
│   ├── database.py            # SQLAlchemy: Segment, Vehicle, Reservation
│   └── schemas.py             # Pydantic schemas
├── api/
│   ├── reservations.py        # GET /api/reservations, POST /api/agent/message
│   ├── vehicles.py            # CRUD /api/vehicles
│   ├── segments.py            # CRUD /api/segments
│   └── admin.py               # GET /admin
├── static/admin.html          # Panel de admin (3 tabs: reservas, vehículos, segmentos)
├── tests/                     # 31 tests
├── seed_data.py               # Datos de demo realistas (6 vehículos, 7 reservas)
├── main.py                    # FastAPI entry point
├── telegram_bot.py            # Telegram bot entry point
├── console.py                 # Demo en consola (sin Telegram)
└── config.py                  # Settings (pydantic-settings, lee .env)
```

## Setup

Requiere [uv](https://docs.astral.sh/uv/).

```bash
uv sync
```

Crea `.venv` con Python 3.11 (fijado en `.python-version`) e instala dependencias del `uv.lock`.

### Variables de entorno

```bash
cp .env.example .env
```

Editá `.env`:

```env
DATABASE_URL=sqlite:///./reservations.db
TELEGRAM_TOKEN=tu_token_de_botfather
OPENAI_API_KEY=tu_api_key
DEBUG=True
```

`TELEGRAM_TOKEN` y `OPENAI_API_KEY` son opcionales para correr tests y la consola de demo.

## Correrlo

### Seed de datos demo

```bash
uv run python seed_data.py
```

Siembra 4 segmentos y 6 vehículos con reservas de distintos estados para probar el agente.

### Demo en consola (sin Telegram)

```bash
uv run python console.py
```

REPL interactivo con el agente real. Requiere `OPENAI_API_KEY` en el `.env`.

### Bot de Telegram

```bash
uv run python telegram_bot.py
```

### Servidor FastAPI (API + panel de admin)

```bash
uv run python main.py
# o
uv run uvicorn main:app --reload
```

Panel de admin: `http://localhost:8000/admin`

## API

| Método | Endpoint | Descripción |
|--------|----------|-------------|
| GET | `/api/reservations` | Lista todas las reservas con nombre de vehículo |
| POST | `/api/agent/message` | `{"message": "...", "session_id": "..."}` → `{"response": "..."}` |
| GET | `/api/vehicles` | Lista vehículos con segmento y precio |
| POST | `/api/vehicles` | Crear vehículo |
| PUT | `/api/vehicles/{id}` | Actualizar vehículo |
| DELETE | `/api/vehicles/{id}` | Eliminar vehículo (si no tiene reservas) |
| GET | `/api/segments` | Lista segmentos con precio por día |
| POST | `/api/segments` | Crear segmento |
| PUT | `/api/segments/{id}` | Actualizar precio/descripción |
| DELETE | `/api/segments/{id}` | Eliminar segmento (si no tiene vehículos) |
| GET | `/admin` | Panel HTML con gestión completa |

## Modelo de datos

Los **segmentos** definen el precio por día y agrupan vehículos por categoría. Son configurables desde el panel de admin sin tocar código.

| Segmento | Precio/día | Descripción |
|----------|-----------|-------------|
| Economico | $8.000 | Hatchbacks y modelos base |
| Plata | $12.000 | Sedans AT de gama media-alta |
| SUV | $15.000 | SUVs y crossovers |
| PickUp | $18.000 | Camionetas y pickups |

Cada **vehículo** tiene: nombre, segmento (FK), transmisión (AT/MT), combustible (NAFTA/GNC/GASOIL), asientos, y ventana de disponibilidad.

## Tests

```bash
uv run pytest tests/ -v
```

31 tests cubriendo modelos, servicio, tools, agente mock y endpoints de API.

## Arquitectura del agente

Cada usuario de Telegram tiene su propia instancia de `AgentExecutor` con `ConversationBufferMemory`, gestionada por `AgentSessionManager`. Las sesiones expiran tras 2 horas de inactividad (máximo 500 sesiones activas con evicción LRU).

```
Telegram / Console / API
        ↓ mensaje
AgentSessionManager (sesión por user_id, TTL 2h, max 500)
        ↓
AgentExecutor (LangChain) + ConversationBufferMemory
        ↓ decide qué tool usar
list_vehicles / check_availability / create_reservation
        ↓
ReservationService → SQLite / PostgreSQL
```
