# AGX Deployment Guide

## Prerequisites

- Docker & Docker Compose
- Python 3.11+
- Node.js 20+
- PostgreSQL 16
- Redis 7

## Quick Start (Development)

```bash
# Clone and enter the project
git clone <repo> agx && cd agx

# Copy environment
cp .env.example .env

# Start development stack
make dev

# Or manually:
docker-compose -f docker/docker-compose.dev.yml up -d
```

Services will be available at:
- Frontend: http://localhost:3000
- API: http://localhost:8000
- API Docs: http://localhost:8000/docs
- vLLM: http://localhost:8001
- Prometheus: http://localhost:9090
- Grafana: http://localhost:3001 (admin/admin)
- Loki: http://localhost:3100

## Production Deployment

### Docker Compose

```bash
# Set production environment variables
export POSTGRES_DB=agx
export POSTGRES_USER=agx
export POSTGRES_PASSWORD=<secure-password>
export JWT_SECRET_KEY=<random-64-char-key>
export SENTRY_DSN=<your-sentry-dsn>

# Deploy
docker-compose -f docker/docker-compose.prod.yml up -d

# Run database migrations
docker-compose -f docker/docker-compose.prod.yml exec server alembic upgrade head
```

### Kubernetes

```bash
# Create namespace
kubectl create namespace agx

# Apply configurations
kubectl apply -f infrastructure/kubernetes/configmaps/
kubectl apply -f infrastructure/kubernetes/services/
kubectl apply -f infrastructure/kubernetes/deployments/

# Apply ingress
kubectl apply -f infrastructure/kubernetes/services/client.yaml

# Monitor
kubectl get pods -n agx -w
```

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `ENVIRONMENT` | dev/production | development |
| `DATABASE_URL` | PostgreSQL connection | postgresql+asyncpg://agx:agx@localhost:5432/agx |
| `REDIS_URL` | Redis connection | redis://localhost:6379/0 |
| `JWT_SECRET_KEY` | JWT signing key | change-me-in-production |
| `VLLM_BASE_URL` | vLLM API endpoint | http://localhost:8001/v1 |
| `VLLM_MODEL` | LLM model name | meta-llama/Llama-3.1-8B-Instruct |
| `SENTRY_DSN` | Sentry error tracking | (optional) |
| `LOG_JSON` | JSON log format | true |

## Database Migrations

```bash
# Generate migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Rollback
alembic downgrade -1
```

## Scaling

### Horizontal Scaling
- API server: Increase replicas in Kubernetes
- Celery workers: Increase worker count
- vLLM: Scale via request concurrency

### Caching Strategy
- Redis for API response caching (TTL: 5 min)
- Redis session storage for agent conversations
- Database query caching for frequent searches

### Performance Targets
- API response (non-AI): < 300ms
- AI response: Streaming, first token < 500ms
- Database queries: < 50ms (indexed)
