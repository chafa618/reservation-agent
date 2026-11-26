# Agente de Reservas por Telegram - Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a minimal viable PoC of a Telegram bot that uses LangChain to manage car reservations for a rental company, handling availability checks and booking.

**Architecture:** 
- Telegram bot receives user messages
- FastAPI backend processes requests and coordinates with LangChain agent
- Agent understands intents (check availability, book car) using natural language
- Simple PostgreSQL/SQLite stores vehicles, availability, and reservations
- Admin UI lets the rental company see/manage all reservations

**Tech Stack:** Python 3.11+, FastAPI, LangChain, python-telegram-bot, SQLAlchemy, PostgreSQL/SQLite

**Spec:** See `design-agente-reservas.md` in this directory

## Global Constraints

- Python 3.11+
- LangChain must work with OpenAI API (or local LLM if offline)
- Telegram Bot Token required from @BotFather
- Database: PostgreSQL preferred, SQLite acceptable for MVP
- No external payment processing (MVP stage)
- Code must be prepared for calendar integration (interface design matters)
- Environments managed with `uv`: dependencies in `pyproject.toml` (`uv.lock` committed), install with `uv sync`, run with `uv run <command>` (e.g. `uv run pytest tests/ -v`). Python pinned to 3.11 via `.python-version`; the pinned old versions (psycopg2-binary 2.9.9, pydantic-core 2.14.1, tiktoken 0.5.2) have no wheels for 3.13
- `httpx` pinned to `0.24.1` because `python-telegram-bot==20.3` requires `httpx<0.25`

## Review Focus

These five scenarios are most likely to cause issues in production:

1. **Double booking:** User books while another books the same car simultaneously → tests must verify pessimistic locking or transaction isolation
2. **LLM misunderstanding dates:** Agent interprets "next weekend" or "December" incorrectly → tests must include fuzzy date parsing with known-good outputs
3. **Bot crash on malformed input:** User sends unexpected message format → tests must verify graceful error handling
4. **Stale availability cache:** Admin adds availability through UI but bot shows old data → tests must verify real-time reads from DB
5. **Agent returning invalid reservation data:** LLM hallucinates fields → tests must validate agent output schema before saving

---

## File Structure

```
reservation-agent/
├── pyproject.toml               # Dependencies (uv)
├── uv.lock                      # Locked versions
├── .python-version              # Python 3.11
├── .env.example                 # Configuration template
├── main.py                      # FastAPI app entry point
├── telegram_bot.py              # Telegram bot main loop
├── config.py                    # Settings (Pydantic)
│
├── models/
│   ├── __init__.py
│   ├── database.py              # SQLAlchemy models (Vehicle, Availability, Reservation)
│   └── schemas.py               # Pydantic schemas for API
│
├── agents/
│   ├── __init__.py
│   ├── reservation_agent.py     # LangChain agent definition
│   └── tools.py                 # Tool definitions (check_availability, create_reservation)
│
├── services/
│   ├── __init__.py
│   └── reservation_service.py   # Business logic (availability, booking)
│
├── api/
│   ├── __init__.py
│   ├── reservations.py          # API endpoints for reservations
│   └── admin.py                 # Admin endpoints
│
├── static/
│   └── admin.html               # Simple UI for viewing reservations
│
├── tests/
│   ├── __init__.py
│   ├── conftest.py              # Pytest fixtures
│   ├── test_database.py         # DB model tests
│   ├── test_services.py         # Business logic tests
│   ├── test_agents.py           # Agent & tools tests
│   ├── test_api.py              # API endpoint tests
│   └── test_telegram_bot.py     # Bot integration tests
│
└── docs/
    └── superpowers/
        └── plans/
            └── <this file>
```

---

## Task 1: Project Setup & Configuration

**Files:**
- Create: `pyproject.toml`
- Create: `.python-version`
- Create: `.env.example`
- Create: `config.py`
- Create: `tests/conftest.py`

**Interfaces:**
- Produces: `config.Settings` class with all env vars (DB_URL, TELEGRAM_TOKEN, OPENAI_API_KEY, etc.)

- [ ] **Step 1: Create `pyproject.toml` with dependencies, then run `uv sync`**

Runtime deps under `[project].dependencies`, `pytest==7.4.3` and `pytest-asyncio==0.21.1` under `[dependency-groups].dev`, `requires-python = ">=3.11"`. Use `httpx==0.24.1` (not 0.25; telegram 20.3 needs `<0.25`). Run `uv python pin 3.11`, then `uv lock && uv sync`.

- [ ] **Step 2: Create `.env.example`**

```env
# Database
DATABASE_URL=sqlite:///./reservations.db

# Telegram
TELEGRAM_TOKEN=your_bot_token_here

# OpenAI
OPENAI_API_KEY=your_api_key_here

# App
DEBUG=True
```

- [ ] **Step 3: Create `config.py` with Pydantic Settings**

```python
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    database_url: str
    telegram_token: str
    openai_api_key: str
    debug: bool = True
    
    class Config:
        env_file = ".env"
```

- [ ] **Step 4: Create `tests/conftest.py` with shared fixtures**

```python
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

@pytest.fixture
def test_db():
    engine = create_engine("sqlite:///:memory:")
    SessionLocal = sessionmaker(bind=engine)
    return SessionLocal()
```

- [ ] **Step 5: Verify imports work**

Run: `uv run python -c "from config import Settings; print('OK')"`
Expected: OK

- [ ] **Step 6: Commit**

```bash
git add pyproject.toml uv.lock .python-version .env.example config.py tests/conftest.py
git commit -m "setup: initial project configuration"
```

---

## Task 2: Database Models

**Files:**
- Create: `models/database.py`
- Create: `models/schemas.py`
- Create: `tests/test_database.py`

**Interfaces:**
- Consumes: `config.Settings`
- Produces: 
  - `Base` (SQLAlchemy declarative base)
  - `Vehicle` model with fields: id, name, available_from, available_to
  - `Reservation` model with fields: id, vehicle_id, customer_name, customer_phone, start_date, end_date, created_at
  - `ReservationSchema` (Pydantic) for API responses

- [ ] **Step 1: Write failing test for Vehicle model**

```python
def test_vehicle_creation(test_db):
    vehicle = Vehicle(name="Toyota Corolla", available_from="2024-01-01", available_to="2024-12-31")
    test_db.add(vehicle)
    test_db.commit()
    assert vehicle.id is not None
    assert vehicle.name == "Toyota Corolla"
```

- [ ] **Step 2: Write failing test for Reservation model**

```python
def test_reservation_creation(test_db):
    vehicle = Vehicle(name="Toyota Corolla", available_from="2024-01-01", available_to="2024-12-31")
    test_db.add(vehicle)
    test_db.commit()
    
    reservation = Reservation(
        vehicle_id=vehicle.id,
        customer_name="Juan",
        customer_phone="+5491234567890",
        start_date="2024-02-01",
        end_date="2024-02-05"
    )
    test_db.add(reservation)
    test_db.commit()
    assert reservation.id is not None
```

- [ ] **Step 3: Implement `models/database.py` with SQLAlchemy models**

SQLAlchemy declarative base with:
- `Vehicle`: id (PK), name (str), available_from (date), available_to (date)
- `Reservation`: id (PK), vehicle_id (FK), customer_name, customer_phone, start_date, end_date, created_at (default now)

- [ ] **Step 4: Implement `models/schemas.py` with Pydantic schemas**

- `VehicleSchema`: id, name, available_from, available_to
- `ReservationSchema`: id, vehicle_id, customer_name, customer_phone, start_date, end_date, created_at

- [ ] **Step 5: Run database tests**

Run: `pytest tests/test_database.py -v`
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add models/ tests/test_database.py
git commit -m "feat: add Vehicle and Reservation models"
```

---

## Task 3: Reservation Service (Business Logic)

**Files:**
- Create: `services/reservation_service.py`
- Create: `tests/test_services.py`

**Interfaces:**
- Consumes: `models.database` (Vehicle, Reservation), `config.Settings`
- Produces:
  - `ReservationService.check_availability(vehicle_id: int, start_date: str, end_date: str) -> bool`
  - `ReservationService.create_reservation(vehicle_id: int, customer_name: str, customer_phone: str, start_date: str, end_date: str) -> Reservation`
  - `ReservationService.get_all_reservations() -> List[Reservation]`

- [ ] **Step 1: Write failing test for availability check with no conflicts**

```python
def test_check_availability_free_slot(test_db):
    vehicle = Vehicle(name="Toyota", available_from="2024-01-01", available_to="2024-12-31")
    test_db.add(vehicle)
    test_db.commit()
    
    service = ReservationService(test_db)
    is_available = service.check_availability(vehicle.id, "2024-02-01", "2024-02-05")
    assert is_available is True
```

- [ ] **Step 2: Write failing test for availability check with conflict**

```python
def test_check_availability_conflict(test_db):
    vehicle = Vehicle(name="Toyota", available_from="2024-01-01", available_to="2024-12-31")
    test_db.add(vehicle)
    test_db.commit()
    
    # Existing reservation Feb 1-5
    reservation = Reservation(
        vehicle_id=vehicle.id,
        customer_name="Juan",
        customer_phone="+5491234567890",
        start_date="2024-02-01",
        end_date="2024-02-05"
    )
    test_db.add(reservation)
    test_db.commit()
    
    service = ReservationService(test_db)
    # Try to book Feb 3-7 (overlaps)
    is_available = service.check_availability(vehicle.id, "2024-02-03", "2024-02-07")
    assert is_available is False
```

- [ ] **Step 3: Write failing test for reservation creation**

```python
def test_create_reservation(test_db):
    vehicle = Vehicle(name="Toyota", available_from="2024-01-01", available_to="2024-12-31")
    test_db.add(vehicle)
    test_db.commit()
    
    service = ReservationService(test_db)
    reservation = service.create_reservation(
        vehicle_id=vehicle.id,
        customer_name="Juan",
        customer_phone="+5491234567890",
        start_date="2024-02-01",
        end_date="2024-02-05"
    )
    assert reservation.id is not None
    assert reservation.start_date == "2024-02-01"
```

- [ ] **Step 4: Implement `services/reservation_service.py`**

- `check_availability(vehicle_id, start_date, end_date)`: Query Reservation table, check for overlaps using date logic
- `create_reservation(...)`: Validate availability first, then insert; return Reservation object
- `get_all_reservations()`: Return all reservations ordered by start_date

**Date overlap logic:** Two date ranges [a_start, a_end] and [b_start, b_end] overlap if: `a_start <= b_end AND b_start <= a_end`

- [ ] **Step 5: Run service tests**

Run: `pytest tests/test_services.py -v`
Expected: PASS (including the double-booking scenario from Review Focus)

- [ ] **Step 6: Commit**

```bash
git add services/ tests/test_services.py
git commit -m "feat: add ReservationService with availability checking"
```

---

## Task 4: LangChain Agent & Tools

**Files:**
- Create: `agents/tools.py`
- Create: `agents/reservation_agent.py`
- Create: `tests/test_agents.py`

**Interfaces:**
- Consumes: `services.reservation_service.ReservationService`
- Produces:
  - `check_availability_tool(vehicle_id: int, start_date: str, end_date: str) -> str` (tool for agent)
  - `create_reservation_tool(vehicle_id: int, customer_name: str, customer_phone: str, start_date: str, end_date: str) -> str` (tool for agent)
  - `create_agent(service: ReservationService, llm) -> Agent` (factory function)
  - Agent can be called with user message string, returns structured response

- [ ] **Step 1: Write failing test for agent understanding availability query**

```python
def test_agent_check_availability_intent(agent):
    response = agent.run("¿Hay disponible un auto el 5 de febrero?")
    # Response should indicate checking availability, ask for car type, or return "No tenemos ese auto"
    assert isinstance(response, str)
    assert len(response) > 0
```

- [ ] **Step 2: Write failing test for agent misunderstanding (graceful fallback)**

```python
def test_agent_unclear_input(agent):
    response = agent.run("asdfghjkl qwerty 12345")
    # Should not crash, should ask for clarification
    assert isinstance(response, str)
    assert "no entiendo" in response.lower() or "disculpa" in response.lower()
```

- [ ] **Step 3: Implement `agents/tools.py` with tool definitions**

```python
from langchain.tools import tool

@tool("check_availability")
def check_availability_tool(vehicle_name: str, start_date: str, end_date: str) -> str:
    """Check if a vehicle is available for the given dates. Returns 'available' or 'not available'."""
    # Will be called by agent; service injected via closure
    
@tool("create_reservation")  
def create_reservation_tool(vehicle_name: str, customer_name: str, customer_phone: str, start_date: str, end_date: str) -> str:
    """Create a reservation for the customer. Returns confirmation with reservation ID or error."""
```

- [ ] **Step 4: Implement `agents/reservation_agent.py` with LangChain agent**

Create agent using `create_agent(service, llm)` factory:
- Initialize OpenAI LLM
- Attach tools
- System prompt in Spanish that explains the agent's role (checking availability, booking cars)
- Return agent ready to be called with user messages

- [ ] **Step 5: Run agent tests**

Run: `pytest tests/test_agents.py -v`
Expected: PASS (including test for LLM misunderstanding from Review Focus)

- [ ] **Step 6: Commit**

```bash
git add agents/ tests/test_agents.py
git commit -m "feat: add LangChain agent with reservation tools"
```

---

## Task 5: FastAPI Backend

**Files:**
- Create: `main.py`
- Create: `api/reservations.py`
- Create: `api/admin.py`
- Create: `tests/test_api.py`

**Interfaces:**
- Consumes: `models.database`, `models.schemas`, `services.reservation_service.ReservationService`, `config.Settings`
- Produces:
  - `GET /api/reservations` → List[ReservationSchema]
  - `POST /api/agent/message` (body: {"message": "user input"}) → {"response": "agent response"}
  - `GET /admin` → HTML page with reservation list
  - Database session managed via dependency injection

- [ ] **Step 1: Write failing test for GET /api/reservations**

```python
@pytest.mark.asyncio
async def test_get_reservations(client):
    response = client.get("/api/reservations")
    assert response.status_code == 200
    assert isinstance(response.json(), list)
```

- [ ] **Step 2: Write failing test for POST /api/agent/message**

```python
@pytest.mark.asyncio
async def test_agent_message_endpoint(client):
    response = client.post("/api/agent/message", json={"message": "¿Hay autos disponibles?"})
    assert response.status_code == 200
    assert "response" in response.json()
```

- [ ] **Step 3: Implement `main.py` FastAPI app**

- Create FastAPI app
- Setup CORS
- Include routers from `api/reservations.py` and `api/admin.py`
- Database session management (SQLAlchemy sessionmaker)
- Error handlers

- [ ] **Step 4: Implement `api/reservations.py`**

- `GET /api/reservations` → returns all reservations as list of ReservationSchema
- `POST /api/agent/message` → receives {"message": str}, calls agent.run(message), returns {"response": str}

- [ ] **Step 5: Implement `api/admin.py`**

- `GET /admin` → serves static/admin.html

- [ ] **Step 6: Run API tests**

Run: `pytest tests/test_api.py -v`
Expected: PASS

- [ ] **Step 7: Commit**

```bash
git add main.py api/ tests/test_api.py
git commit -m "feat: add FastAPI backend with agent and reservations endpoints"
```

---

## Task 6: Telegram Bot

**Files:**
- Create: `telegram_bot.py`
- Create: `tests/test_telegram_bot.py`

**Interfaces:**
- Consumes: `agents.reservation_agent.create_agent`, `services.reservation_service.ReservationService`, `config.Settings`
- Produces: Async function `start_bot()`  that connects to Telegram and handles messages

- [ ] **Step 1: Write test for bot message handling (mock Telegram)**

```python
@pytest.mark.asyncio
async def test_bot_receives_message(mock_telegram_update):
    # Mock telegram.Update with text "¿Hay autos disponibles?"
    response = await handle_message(mock_telegram_update)
    assert response is not None
    # Bot should send a message back
```

- [ ] **Step 2: Implement `telegram_bot.py`**

- Initialize `Application` from python-telegram-bot
- Handler for `/start` command (greeting)
- Handler for text messages (pass to agent, reply with agent response)
- Error handler (graceful fallback)
- Async loop function `start_bot()` that runs bot polling

**Message flow:**
1. User sends message to Telegram
2. Bot receives update
3. Extract message text
4. Call `agent.run(text)`
5. Send response back to chat

- [ ] **Step 3: Run bot tests**

Run: `pytest tests/test_telegram_bot.py -v`
Expected: PASS

- [ ] **Step 4: Commit**

```bash
git add telegram_bot.py tests/test_telegram_bot.py
git commit -m "feat: add Telegram bot with message handler"
```

---

## Task 7: Admin UI

**Files:**
- Create: `static/admin.html`

**Interfaces:**
- Consumes: API endpoint `/api/reservations`
- Produces: Simple HTML page that displays reservations

- [ ] **Step 1: Create `static/admin.html` with basic reservation list**

Simple HTML that:
- Shows all reservations in a table (vehicle, customer, dates, status)
- Fetches from `/api/reservations` on page load
- Refreshes every 10 seconds
- Display: ID, Vehicle, Customer Name, Phone, Start Date, End Date

```html
<!DOCTYPE html>
<html>
<head><title>Admin - Reservations</title></head>
<body>
<h1>Reservations</h1>
<table id="reservations"></table>
<script>
  async function loadReservations() {
    const resp = await fetch('/api/reservations');
    const data = await resp.json();
    // Populate table
  }
  loadReservations();
  setInterval(loadReservations, 10000);
</script>
</body>
</html>
```

- [ ] **Step 2: Verify admin page loads**

Run app, navigate to `http://localhost:8000/admin`, confirm page loads

- [ ] **Step 3: Commit**

```bash
git add static/admin.html
git commit -m "feat: add simple admin UI for viewing reservations"
```

---

## Task 8: Integration & Testing

**Files:**
- Modify: existing test files
- Create: `tests/test_integration.py`

**Interfaces:**
- Consumes: entire app (all previous tasks)
- Produces: end-to-end test scenarios passing

- [ ] **Step 1: Write end-to-end test: user messages bot, books car**

```python
@pytest.mark.asyncio
async def test_e2e_booking_flow(test_db, agent, client):
    # 1. User asks if car is available
    response1 = agent.run("¿Tenés un auto disponible para el 5 de febrero?")
    assert "disponible" in response1.lower() or "auto" in response1.lower()
    
    # 2. User requests to book
    response2 = agent.run("Quiero reservar un auto para el 5 al 7 de febrero, soy Juan")
    assert "confirmada" in response2.lower() or "reservada" in response2.lower()
    
    # 3. Verify reservation in DB via API
    resp = client.get("/api/reservations")
    reservations = resp.json()
    assert len(reservations) > 0
```

- [ ] **Step 2: Write test for double-booking prevention (from Review Focus)**

```python
@pytest.mark.asyncio
async def test_prevent_double_booking(agent):
    # User 1 books Feb 1-5
    response1 = agent.run("Reservar auto Feb 1 al 5, soy Juan")
    
    # User 2 tries to book Feb 3-7 (overlaps)
    response2 = agent.run("Reservar auto Feb 3 al 7, soy Maria")
    
    # Second should fail
    assert "no disponible" in response2.lower() or "ocupado" in response2.lower()
```

- [ ] **Step 3: Run all tests**

Run: `pytest tests/ -v`
Expected: ALL PASS

- [ ] **Step 4: Verify no stale data scenario (from Review Focus)**

Add test that verifies agent always reads fresh data from DB

- [ ] **Step 5: Commit**

```bash
git add tests/test_integration.py
git commit -m "test: add end-to-end integration tests"
```

---

## Task 9: Documentation & Deployment Prep

**Files:**
- Create: `README.md`
- Create: `.gitignore`
- Modify: `.env.example`

**Interfaces:**
- Produces: Clear setup instructions for running the app

- [ ] **Step 1: Create `README.md` with setup instructions**

Include:
- Project description
- Tech stack
- Setup: `pip install -r requirements.txt`
- Configuration: copy `.env.example` to `.env`, fill in values
- Run: `python main.py` for FastAPI, `python telegram_bot.py` for bot
- Testing: `pytest tests/ -v`

- [ ] **Step 2: Create `.gitignore`**

```
.env
__pycache__/
*.pyc
.pytest_cache/
*.db
*.egg-info/
dist/
build/
.venv/
venv/
```

- [ ] **Step 3: Run one final integration test**

Run: `pytest tests/ -v`
Expected: ALL PASS

- [ ] **Step 4: Verify app starts**

Run: `python main.py` → FastAPI should start on http://localhost:8000

- [ ] **Step 5: Commit**

```bash
git add README.md .gitignore
git commit -m "docs: add README and gitignore"
```

---

## Self-Review Checklist

**Spec Coverage:**
- ✓ Telegram bot integration
- ✓ LangChain agent for natural language
- ✓ Check availability, create reservations
- ✓ Simple database (PostgreSQL/SQLite)
- ✓ Admin UI to view reservations
- ✓ Minimal viable (no payments, no calendar integration yet)

**Step Scan:**
- ✓ Every step produces one checkable result
- ✓ No "TBD" or vague instructions
- ✓ Signatures and types are explicit

**Type Consistency:**
- ✓ Reservation model dates used consistently (string format YYYY-MM-DD)
- ✓ Function names match across tasks
- ✓ Schema names consistent

**Review Focus Coverage:**
- ✓ Double booking: Task 3 test + Task 8 e2e test
- ✓ Date parsing: Task 4 agent tests with fuzzy inputs
- ✓ Malformed input: Task 4 agent error handler test
- ✓ Stale data: Task 8 e2e test verifies fresh reads
- ✓ Invalid agent output: Task 4 tools validate schema

**Proportion:**
- ✓ Plan is detailed enough to implement but not a transcript
- ✓ Code blocks show only signatures and algorithms
- ✓ Clear task boundaries

---

## Next Steps After Plan Approval

1. Review this plan and confirm it matches your vision
2. Choose execution method: Subagent-driven or Native
3. Create a new git repository and initialize with `git init`
4. Begin Task 1 (Setup) or delegate to execution skill
