#!/usr/bin/env bash
set -euo pipefail

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m'

log()  { echo -e "${CYAN}[setup]${NC} $1"; }
ok()   { echo -e "${GREEN}[✓]${NC} $1"; }
warn() { echo -e "${YELLOW}[!]${NC} $1"; }
err()  { echo -e "${RED}[✗]${NC} $1"; exit 1; }

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

log "AGX Development Setup"
log "====================="
echo ""

# ─── Prerequisites ───────────────────────────────────────────────
log "Checking prerequisites..."

command -v docker >/dev/null 2>&1 || err "Docker not found. Install from https://docs.docker.com/get-docker/"
ok "Docker: $(docker --version)"

docker compose version >/dev/null 2>&1 || err "Docker Compose not found."
ok "Docker Compose: $(docker compose version)"

if command -v python3 &>/dev/null; then
  ok "Python: $(python3 --version)"
else
  warn "Python 3 not found (not required if using Docker)"
fi

if command -v node &>/dev/null; then
  ok "Node: $(node --version)"
else
  warn "Node.js not found (not required if using Docker)"
fi

echo ""

# ─── .env ────────────────────────────────────────────────────────
log "Checking environment..."

if [ ! -f .env ]; then
  if [ -f .env.example ]; then
    cp .env.example .env
    ok "Created .env from .env.example"
  else
    err "No .env or .env.example found"
  fi
else
  ok ".env exists"
fi

echo ""

# ─── Docker Compose ──────────────────────────────────────────────
log "Starting services..."

COMPOSE_CMD="docker compose -p agx"
COMPOSE_FILE="docker/docker-compose.dev.yml"

$COMPOSE_CMD -f "$COMPOSE_FILE" up -d 2>&1 || err "Failed to start Docker Compose"
ok "All services started"

echo ""

# ─── Wait for health ──────────────────────────────────────────────
log "Waiting for services to be healthy..."

wait_for_service() {
  local name=$1
  local max=60
  local count=0
  while [ $count -lt $max ]; do
    if $COMPOSE_CMD -f "$COMPOSE_FILE" ps "$name" 2>/dev/null | grep -q "healthy"; then
      ok "$name is healthy"
      return 0
    fi
    sleep 2
    count=$((count + 1))
  done
  warn "$name did not become healthy within ${max}s (may still be starting)"
}

wait_for_service postgres
wait_for_service redis

# Give server a moment to start
sleep 3

echo ""

# ─── Migrations ──────────────────────────────────────────────────
log "Running database migrations..."
$COMPOSE_CMD -f "$COMPOSE_FILE" exec -T server alembic upgrade head 2>/dev/null && {
  ok "Migrations applied"
} || {
  warn "Migrations failed — server may not be ready yet. Run 'make migrate' later."
}
echo ""

# ─── Seed data ───────────────────────────────────────────────────
log "Checking for seed data..."
SEEN_COUNT=$($COMPOSE_CMD -f "$COMPOSE_FILE" exec -T server python -c "
from app.db.session import async_session_factory
from app.db.repositories.vehicle_repo import VehicleRepository
import asyncio
async def check():
    async with async_session_factory() as s:
        r = VehicleRepository(s)
        _, t = await r.search(limit=1)
        print(t)
asyncio.run(check())
" 2>/dev/null || echo "0")

if [ "$SEEN_COUNT" = "0" ] || [ -z "$SEEN_COUNT" ]; then
  log "Seeding 50 sample vehicles..."
  $COMPOSE_CMD -f "$COMPOSE_FILE" exec -T server python scripts/seed.py --quick 2>/dev/null && {
    ok "Seed data loaded"
  } || {
    warn "Seeding failed — run 'make seed-quick' later"
  }
else
  ok "Database already has $SEEN_COUNT vehicles"
fi

echo ""

# ─── Qdrant sync ─────────────────────────────────────────────────
log "Syncing vector store..."
$COMPOSE_CMD -f "$COMPOSE_FILE" exec -T server python -m scripts.sync_qdrant 2>/dev/null && {
  ok "Qdrant synced"
} || {
  warn "Qdrant sync failed — run 'make sync-qdrant' later"
}

echo ""

# ─── vLLM model check ────────────────────────────────────────────
log "Checking vLLM..."
wait_for_vllm() {
  local max=180
  local count=0
  while [ $count -lt $max ]; do
    local status=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:8001/v1/models 2>/dev/null || echo "000")
    if [ "$status" = "200" ]; then
      return 0
    fi
    local remaining=$((max - count))
    warn "vLLM not ready yet (HTTP $status). retrying in 5s... [$((count+1))/180]"
    sleep 5
    count=$((count + 1))
  done
  return 1
}

if wait_for_vllm; then
  ok "vLLM is online"
else
  warn "vLLM did not become ready within 15 minutes. model download may still be in progress."
  warn "The app will fall back to offline mode until vLLM is ready"
fi

echo ""
log "========================"
ok "Setup complete!"
echo ""
echo -e "  ${CYAN}Frontend:${NC}  http://localhost:3000"
echo -e "  ${CYAN}API:${NC}       http://localhost:8000"
echo -e "  ${CYAN}Docs:${NC}      http://localhost:8000/docs"
echo ""
echo -e "  ${YELLOW}AI Status:${NC} http://localhost:8001/v1/models (200 = online)"
echo ""
