# Reservation Agent - Telegram Bot

A conversational AI agent for managing car reservations through Telegram, powered by LangChain and OpenAI.

## Overview

This project provides a Telegram bot that uses a LangChain agent to handle car rental reservations in natural language (Spanish). The agent can:

- Check vehicle availability
- Create new reservations
- Manage booking dates and customer information

## Tech Stack

- **Backend:** Python 3.11+, FastAPI
- **AI:** LangChain, OpenAI API
- **Chat:** Telegram Bot API
- **Database:** SQLAlchemy (PostgreSQL or SQLite)
- **Testing:** Pytest

## Project Structure

```
reservation-agent/
├── models/              # Database models and schemas
├── agents/              # LangChain agent definitions
├── services/            # Business logic
├── api/                 # FastAPI endpoints
├── static/              # Admin UI
├── tests/               # Test suite
├── main.py              # FastAPI app entry point
├── telegram_bot.py      # Telegram bot entry point
├── config.py            # Configuration
└── requirements.txt     # Dependencies
```

## Setup

### 1. Create Virtual Environment

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure Environment

Copy `.env.example` to `.env` and fill in your values:

```bash
cp .env.example .env
```

**Required:**
- `TELEGRAM_TOKEN`: Get from @BotFather on Telegram
- `OPENAI_API_KEY`: Your OpenAI API key
- `DATABASE_URL`: Database connection string (default: SQLite)

### 4. Initialize Database

```bash
# Database will be created on first run
# Run tests to verify setup
pytest tests/ -v
```

## Running the Application

### FastAPI Backend (for API and Admin UI)

```bash
python main.py
```

Access admin UI at: `http://localhost:8000/admin`

### Telegram Bot

```bash
python telegram_bot.py
```

The bot will start polling for messages.

## API Endpoints

- `GET /api/reservations` - List all reservations
- `POST /api/agent/message` - Send message to agent
- `GET /admin` - Admin dashboard

## Testing

```bash
pytest tests/ -v
```

## Implementation Plan

See `docs/superpowers/plans/plan-agente-reservas.md` for detailed implementation tasks and architecture decisions.

## Development Guide

This project follows Test-Driven Development (TDD):

1. Each task has explicit test cases
2. Tests must pass before proceeding
3. Code is organized by responsibility
4. Regular commits track progress

## Next Steps

1. Follow the implementation plan in `docs/superpowers/plans/`
2. Start with Task 1: Project Setup (already partially done)
3. Use `pytest tests/ -v` frequently to verify progress
4. Commit after each completed task

## Author

Generated with Claude Code - Superpower Planning
