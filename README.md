# IVR Agent-as-a-Service Platform

Multi-agent AI platform that converts SOW documents or prompts into deployable IVR configs.

## Requirements

- **Python 3.12+** (tested on Python 3.14)
- PostgreSQL 16+ (or use Docker Compose)
- Redis 7+ (or use Docker Compose)

## Quick Start (Docker Compose - Recommended)

```bash
cp .env.example .env
# Add your OPENAI_API_KEY to .env
docker compose up -d
docker compose exec api alembic upgrade head
```

API docs: http://localhost:8000/docs  
Celery monitor: http://localhost:5555

## Local Development Setup

### 1. Create virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
pip install -r requirements-dev.txt  # For testing
```

### 3. Setup environment variables

```bash
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY
```

### 4. Start PostgreSQL and Redis

Using Docker:
```bash
docker run -d --name ivr-postgres -e POSTGRES_USER=ivr -e POSTGRES_PASSWORD=ivr -e POSTGRES_DB=ivr_platform -p 5432:5432 postgres:16-alpine
docker run -d --name ivr-redis -p 6379:6379 redis:7-alpine
```

### 5. Run database migrations

```bash
alembic upgrade head
```

### 6. Start the application

```bash
# Terminal 1: Start API
uvicorn app.main:app --reload

# Terminal 2: Start Celery worker
celery -A app.tasks.celery_app worker -Q flow_generation,simulation,deployment -l info

# Terminal 3: Start Flower (optional)
celery flower -A app.tasks.celery_app --port=5555
```

## Generate a Flow

```bash
curl -X POST http://localhost:8000/api/v1/flows/generate \
  -H "X-API-Key: your-api-key" \
  -H "Content-Type: application/json" \
  -d '{
    "project_id": "...",
    "source": "prompt",
    "prompt": "Build an IVR for Acme Bank with sales and support"
  }'
```

## Run Tests

```bash
pytest tests/ -v
```

## Architecture

Multi-agent LangChain pipeline:

```
SOWParser → FlowArchitect → PromptGenerator ──┐
                                               ├→ Orchestrator → Deployment
                         RoutingLogic ─────────┘
                                   ↑
                              QASimulator (zero-LLM, pure Python graph traversal)
```

- **FastAPI** + async SQLAlchemy (PostgreSQL) for the API layer
- **Celery** + Redis for async flow generation and simulation tasks
- **Twilio** webhook adapter for live IVR call serving
- **Redis** for per-call session state during Twilio interactions

## Python 3.14 Compatibility

This project has been updated to work with Python 3.14. The following packages were upgraded:
- `asyncpg`: 0.29.0 → 0.31.0
- `pydantic`: 2.7.0 → 2.12.5
- `uvloop`: 0.19.0 → 0.21.0
- `langchain`: 0.2.0 → 0.3.23

See `docs/superpowers/plans/2026-04-07-ivr-platform-build.md` for the full implementation plan.
