#!/bin/bash
set -euo pipefail

echo "=== AGX Platform Setup ==="

# Check prerequisites
command -v docker >/dev/null 2>&1 || { echo "Docker is required"; exit 1; }
command -v python3 >/dev/null 2>&1 || { echo "Python 3 is required"; exit 1; }
command -v node >/dev/null 2>&1 || { echo "Node.js is required"; exit 1; }

# Copy environment file
if [ ! -f .env ]; then
    cp .env.example .env
    echo "Created .env from .env.example - update with your values"
fi

# Install server dependencies
echo "Installing server dependencies..."
cd server
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cd ..

# Install client dependencies
echo "Installing client dependencies..."
cd client
npm install
cd ..

# Start infrastructure
echo "Starting infrastructure services..."
docker-compose -f docker/docker-compose.dev.yml up -d postgres redis

# Wait for database
echo "Waiting for database..."
sleep 5

# Run migrations
echo "Running database migrations..."
cd server
source .venv/bin/activate
alembic upgrade head
cd ..

echo "=== Setup Complete ==="
echo "Run 'make dev' to start the development stack"
