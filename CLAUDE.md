# CLAUDE.md — reservation-agent

## Proyecto

MVP de agente conversacional para reservas de autos vía Telegram.  
El cliente final configura segmentos y precios desde el panel admin sin tocar código.

- **Stack**: Python 3.11, FastAPI, SQLAlchemy (SQLite dev / Postgres prod), LangChain + OpenAI gpt-4o-mini
- **Interfaces**: Telegram bot, console REPL, panel admin HTML
- **Deploy**: Render.com — branch `deploy/railway`, también sirve para Railway
- **Repo**: https://github.com/chafa618/reservation-agent

---

## Estructura del proyecto

```
agents/          # reservation_agent.py (LangChain), mock_agent.py (tests), tools.py
api/             # routers FastAPI: vehicles, segments, reservations, admin, auth
models/          # database.py (SQLAlchemy), schemas.py (Pydantic)
services/        # reservation_service.py — lógica de negocio
tests/           # pytest, conftest.py con fixtures de DB en memoria
config.py        # Settings (pydantic-settings, .env)
main.py          # entrypoint FastAPI
telegram_bot.py  # bot de Telegram
console.py       # REPL de consola
```

---

## Comandos habituales

```bash
# Instalar dependencias
uv sync

# Levantar el servidor
uv run uvicorn main:app --reload

# Tests
uv run pytest

# Tests con output visible
uv run pytest -s -v

# Linting + format check
uv run ruff check .
uv run ruff format --check .

# Aplicar formato
uv run ruff format .

# Bot de Telegram
uv run python telegram_bot.py

# Consola REPL
uv run python console.py
```

---

## Reglas de desarrollo

### Python / FastAPI
- Usar `uv` para todo (no `pip` directo).
- Line length: 100 (configurado en Ruff).
- Imports ordenados con isort (Ruff regla `I`).
- No mocks de DB en tests — los tests usan SQLite en memoria vía `conftest.py`.
- Validación solo en boundaries del sistema (input de usuario, payloads externos); confiar en SQLAlchemy y Pydantic internamente.

### Agente
- El agente multi-turn usa `AgentSessionManager` con TTL 2h y máximo 500 sesiones.
- Para tests del agente usar `MockAgent` (rule-based, sin LLM).
- Las tools del agente están en `agents/tools.py` — no duplicar lógica que ya existe en `services/`.

### Auth
- HTTP Basic Auth en `/admin` y todos los endpoints de escritura.
- Credenciales vienen de `ADMIN_USERNAME` y `ADMIN_PASSWORD` en env/config.

### Base de datos
- Hoy no hay Alembic: cambios de schema requieren borrar la DB y recrearla.
- `reservations.db` = producción local, `test_api.db` = tests de API (no commitear).
- En Render usa Postgres (variable `DATABASE_URL`).

### Commits
- Formato: `type: descripción corta` (feat, fix, refactor, chore, docs, test).
- No commitear `.db` files, `.env`, ni `__pycache__`.

---

## Variables de entorno

| Variable           | Descripción                        | Requerida |
|--------------------|------------------------------------|-----------|
| `OPENAI_API_KEY`   | API key de OpenAI                  | Sí        |
| `TELEGRAM_TOKEN`   | Token del bot de Telegram          | Sí (bot)  |
| `ADMIN_USERNAME`   | Usuario del panel admin            | Sí        |
| `ADMIN_PASSWORD`   | Contraseña del panel admin         | Sí        |
| `DATABASE_URL`     | URL de Postgres (solo en prod)     | No (dev)  |

Crear un `.env` local copiando `.env.example`.

---

## Estado actual (nov 2026)

- 31 tests pasando, linting clean.
- Deploy en Render.com pendiente de verificar end-to-end.
- Free tier de Render se duerme tras 15 min sin tráfico — workaround: cron ping.
- Pendiente: Alembic, filtros por combustible/transmisión en el agente, auth JWT.
