# Reservation Agent

Telegram bot para alquiler de autos con un agente conversacional en español, construido con LangChain y OpenAI.

## Qué hace

- Entiende lenguaje natural para consultar disponibilidad y hacer reservas
- Mantiene conversaciones multi-turno por usuario (memoria por sesión)
- Panel de admin web para ver todas las reservas en tiempo real

## Stack

| Capa | Tecnología |
|------|-----------|
| Bot | python-telegram-bot 20.3 |
| Agente | LangChain 0.1 + OpenAI gpt-4o-mini |
| API | FastAPI + Uvicorn |
| DB | SQLAlchemy + SQLite (o PostgreSQL) |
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
│   └── reservation_service.py # Lógica de negocio (disponibilidad, reservas)
├── models/
│   ├── database.py            # SQLAlchemy: Vehicle, Reservation
│   └── schemas.py             # Pydantic schemas
├── api/
│   ├── reservations.py        # GET /api/reservations, POST /api/agent/message
│   └── admin.py               # GET /admin
├── static/admin.html          # Panel de admin
├── tests/                     # 31 tests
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

### Demo en consola (sin Telegram)

```bash
uv run python console.py
```

Siembra 3 autos de ejemplo y abre un REPL. Requiere `OPENAI_API_KEY` en el `.env`.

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
| GET | `/admin` | Panel HTML con autorefresh |

## Tests

```bash
uv run pytest tests/ -v
```

31 tests cubriendo modelos, servicio, tools, agente mock y endpoints de API.

## Arquitectura del agente

Cada usuario de Telegram tiene su propia instancia de `AgentExecutor` con `ConversationBufferMemory`, gestionada por `AgentSessionManager`. Esto permite conversaciones multi-turno donde el agente recuerda el contexto ("el auto que mencioné antes", "las mismas fechas").

```
Telegram/Console
      ↓ mensaje
AgentSessionManager (session por user_id)
      ↓
AgentExecutor (LangChain) + ConversationBufferMemory
      ↓ decide qué tool usar
Tools: list_vehicles / check_availability / create_reservation
      ↓
ReservationService → SQLite/PostgreSQL
```
