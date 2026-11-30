.PHONY: dev dev-build dev-detach dev-down prod prod-build prod-down \
        prod-logs migrate migrate-create migrate-rollback test test-coverage \
        lint lint-server lint-client clean monitoring-logs shell-server shell-db \
        seed seed-csv sync-qdrant ollama-pull dev-gpu help

COMPOSE = docker compose
COMPOSE_DEV = $(COMPOSE) -f docker/docker-compose.dev.yml
COMPOSE_PROD = $(COMPOSE) -f docker/docker-compose.prod.yml

# Development
dev:
	bash scripts/setup.sh

dev-build:
	$(COMPOSE_DEV) up --build

dev-detach:
	$(COMPOSE_DEV) up -d

dev-gpu:
	$(COMPOSE_DEV) --profile gpu up -d

ollama-pull:
	$(COMPOSE_DEV) --profile models run --rm ollama-init

dev-down:
	$(COMPOSE_DEV) down

dev-logs:
	$(COMPOSE_DEV) logs -f

# Production
prod:
	$(COMPOSE_PROD) up -d

prod-build:
	$(COMPOSE_PROD) up -d --build

prod-down:
	$(COMPOSE_PROD) down

prod-logs:
	$(COMPOSE_PROD) logs -f

# Database migrations
migrate:
	$(COMPOSE_DEV) exec server alembic upgrade head

migrate-create:
	$(COMPOSE_DEV) exec server alembic revision --autogenerate -m "$(name)"

migrate-rollback:
	$(COMPOSE_DEV) exec server alembic downgrade -1

# Seeding
seed:
	$(COMPOSE_DEV) exec server python scripts/seed.py

seed-quick:
	$(COMPOSE_DEV) exec server python scripts/seed.py --quick

seed-csv:
	$(COMPOSE_DEV) exec server python scripts/seed_from_csv.py

sync-qdrant:
	$(COMPOSE_DEV) exec server python -m scripts.sync_qdrant

# Testing
test:
	$(COMPOSE_DEV) exec server pytest

test-coverage:
	$(COMPOSE_DEV) exec server pytest --cov=app --cov-report=term-missing

# Linting
lint-server:
	$(COMPOSE_DEV) exec server ruff check .

lint-client:
	cd client && npx next lint

lint: lint-server lint-client

# Cleanup
clean:
	$(COMPOSE_DEV) down -v
	$(COMPOSE_PROD) down -v
	docker system prune -f

# Monitoring
monitoring-logs:
	$(COMPOSE_PROD) logs -f prometheus grafana loki

# Shell access
shell-server:
	$(COMPOSE_DEV) exec server /bin/bash

shell-db:
	$(COMPOSE_DEV) exec postgres psql -U agx

# Help
help:
	@echo "AGX Makefile"
	@echo "-------------"
	@echo "Commands:"
	@echo "  dev             Start development stack"
	@echo "  dev-detach      Start in background"
	@echo "  dev-build       Rebuild and start"
	@echo "  dev-down        Stop all services"
	@echo "  migrate         Run database migrations"
	@echo "  seed            Seed 200 vehicles"
	@echo "  seed-quick      Seed 50 vehicles"
	@echo "  seed-csv        Seed from Cars Datasets 2025.csv"
	@echo "  test            Run pytest"
	@echo "  lint            Run linters"
	@echo "  shell-server    Open bash in server container"
	@echo "  shell-db        Open psql in database"
	@echo "  sync-qdrant     Index all vehicles into Qdrant"
	@echo "  clean           Remove all containers + volumes"
