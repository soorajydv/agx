# AGX - AI Vehicle Marketplace

Production-grade, enterprise-level AI-powered vehicle marketplace platform with intelligent agents for buying and selling vehicles (Nepal market).

## Architecture

```
agx/
├── client/          # Next.js 15 Frontend (TypeScript, TailwindCSS, Zustand)
├── server/          # FastAPI Backend (Pydantic v2, SQLAlchemy async, Celery)
├── shared/          # Python & TypeScript Contracts
├── docker/          # Docker Compose (dev + prod) & Dockerfiles
├── monitoring/      # Prometheus, Grafana, Loki, Sentry configs
├── infrastructure/  # Kubernetes manifests & setup scripts
└── docs/            # Architecture, API, Deployment guides
```

## Prerequisites

- **Docker & Docker Compose** (recommended for full stack)
- **Python 3.11+** (for local backend dev)
- **Node.js 20+** (for local frontend dev)

## Quick Start (Docker)

```bash
# 1. Clone and enter the project
git clone <repo> agx && cd agx

# 2. Copy environment config
cp .env.example .env

# 3. Start everything (PostgreSQL, Redis, API, Frontend, Celery)
make dev

# Or run in detached mode:
make dev-detach
```

Wait for all services to be healthy, then:

```bash
# 4. Run database migrations
make migrate

# 5. Seed sample data (200 vehicles, test users, listings)
#    Login at http://localhost:3000/login first, then:
curl -X POST http://localhost:8000/api/v1/seed/quick
```

## URLs (Development)

| Service | URL |
|---------|-----|
| Frontend | http://localhost:3000 |
| API | http://localhost:8000 |
| API Docs (Swagger) | http://localhost:8000/docs |
| API Docs (ReDoc) | http://localhost:8000/redoc |
| PostgreSQL | localhost:5432 (user: agx, pass: agx, db: agx) |
| Redis | localhost:6379 |
| vLLM | http://localhost:8001/v1 |

## Test Credentials (after seeding)

| Role | Email | Password |
|------|-------|----------|
| Admin | admin@agx.com | admin123 |
| Buyer | buyer@agx.com | buyer123 |
| Seller | seller@agx.com | seller123 |
| Test | test@agx.com | test1234 |

## Seeding the Database

After running `make migrate`, seed sample data:

```bash
# Quick seed (50 vehicles, no auth needed):
curl -X POST http://localhost:8000/api/v1/seed/quick

# Or full seed (200 vehicles) - requires admin auth token:
TOKEN=$(curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@agx.com","password":"admin123"}' | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

curl -X POST http://localhost:8000/api/v1/seed/database \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"vehicle_count": 200}'

# Standalone CLI (from server/ directory):
cd server && python scripts/seed.py
```

## Manual Setup (without Docker)

### Backend

```bash
cd server
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Start PostgreSQL and Redis manually, then:
alembic upgrade head
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### Frontend

```bash
cd client
npm install
npm run dev
```

## Makefile Commands

```bash
make dev            # Start development stack (Docker)
make dev-detach     # Start in background
make dev-build      # Rebuild and start
make dev-down       # Stop all services

make migrate        # Run DB migrations
make migrate-create name="description"  # Create new migration
make migrate-rollback  # Rollback last migration

make test           # Run pytest
make lint           # Run ruff + next lint
make clean          # Remove all containers + volumes

make shell-server   # Open bash in server container
make shell-db       # Open psql in database
```

## API Overview

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | /api/v1/auth/register | Create account |
| POST | /api/v1/auth/login | Login |
| GET | /api/v1/auth/me | Current user |
| GET | /api/v1/vehicles/search | Search vehicles |
| GET | /api/v1/vehicles/{id} | Vehicle details |
| POST | /api/v1/agents/buy | Buy Agent chat |
| POST | /api/v1/agents/sell | Sell Agent chat |
| WS | /api/v1/chat/ws/{type}/{session} | Real-time chat |
| POST | /api/v1/seed/database | Seed data (admin) |
| POST | /api/v1/seed/quick | Quick seed |
| GET | /health | Health check |
| GET | /metrics | Prometheus metrics |

## Make Commands Summary

| Command | What it does |
|---------|-------------|
| `make dev` | Start full stack (docker-compose up) |
| `make migrate` | `alembic upgrade head` inside server container |
| `make test` | `pytest` inside server container |
| `make lint` | `ruff check .` + `next lint` |
| `make clean` | Remove all containers + volumes |

## Project Status

**MVP Features** (Current):
- Buy Agent: conversational search, smart filtering, ranking, explainable recommendations
- Sell Agent: auto-generated titles, SEO descriptions, market pricing, quality scoring
- Real-time WebSocket chat with streaming AI responses
- User auth (JWT) with role-based access
- PostgreSQL with async SQLAlchemy, Redis caching
- Prometheus metrics, Grafana dashboards, Loki logs, Sentry errors
- Full Docker + Kubernetes deployment configs

**Future Agents** (Planned):
- Price Prediction Agent
- Fraud Detection Agent
- Image Inspection Agent
- Recommendation Engine
- Dealer Assistant

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | Next.js 15, TypeScript, TailwindCSS, Zustand, React Query |
| Backend | FastAPI, Pydantic v2, SQLAlchemy async, Celery |
| Database | PostgreSQL 16 (asyncpg), Redis 7 |
| AI | vLLM, Meta Llama 3.1/ Qwen, OpenAI-compatible API |
| Auth | JWT access + refresh tokens, bcrypt |
| Observability | Prometheus, Grafana, Loki, Sentry, OpenTelemetry |
| Orchestration | Docker Compose, Kubernetes |
