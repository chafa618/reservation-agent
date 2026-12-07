---
description: Launch and drive the reservation-agent FastAPI server for manual testing
---

# Run — reservation-agent

## Prerequisitos

- `.env` en la raíz con `OPENAI_API_KEY`, `ADMIN_USERNAME`, `ADMIN_PASSWORD`
- Puerto 8001 libre (el 8000 suele estar ocupado por otra instancia)

## Levantar el servidor

```bash
cd /Users/fernando/projects/reservation-agent
uv run uvicorn main:app --port 8001
```

En background (para seguir usando la terminal):

```bash
uv run uvicorn main:app --port 8001 > /tmp/server.log 2>&1 &
sleep 3 && curl -s http://localhost:8001/ | python3 -m json.tool
```

Respuesta esperada: `{"status":"ok","admin":"/admin","api":"/api/reservations"}`

## Smoke tests con curl

```bash
BASE=http://localhost:8001

# Listar vehículos (requiere auth)
curl -s "$BASE/api/vehicles/" -u admin:password | python3 -m json.tool

# Enviar mensaje al agente (sin auth)
curl -s -X POST "$BASE/api/agent/message" \
  -H "Content-Type: application/json" \
  -d '{"user_id": "test1", "message": "qué autos tienen?"}' \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['response'])"

# Filtrar por combustible
curl -s -X POST "$BASE/api/agent/message" \
  -H "Content-Type: application/json" \
  -d '{"user_id": "test2", "message": "quiero algo a GNC"}' \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['response'])"

# Filtrar por transmisión
curl -s -X POST "$BASE/api/agent/message" \
  -H "Content-Type: application/json" \
  -d '{"user_id": "test3", "message": "necesito caja automática"}' \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['response'])"
```

## Panel admin

Abrir en el browser: http://localhost:8001/admin  
Credenciales: las de `ADMIN_USERNAME` / `ADMIN_PASSWORD` del `.env`

## Consola REPL (sin servidor)

```bash
uv run python console.py
```

## Tests

```bash
uv run pytest tests/ --ignore=tests/evals -q        # rápido
uv run pytest tests/ -s -v                           # con output
uv run pytest tests/evals/ -m eval -s               # evals (requiere OPENAI_API_KEY)
```

## Notas

- Si el puerto 8000 está ocupado, siempre usar 8001.
- La DB de dev es `reservations.db` (SQLite). No commitear.
- Seed data se carga automáticamente al iniciar si la DB está vacía (ver `seed_data.py`).
