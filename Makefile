.PHONY: help setup start stop restart clean test migrate load-data shell

help:
	@echo "MovieRec API - Available Commands"
	@echo "=================================="
	@echo ""
	@echo "Setup & Installation:"
	@echo "  make setup         - Complete automated setup"
	@echo "  make install       - Install Python dependencies only"
	@echo ""
	@echo "Database:"
	@echo "  make db-start      - Start PostgreSQL container"
	@echo "  make db-stop       - Stop PostgreSQL container"
	@echo "  make db-restart    - Restart PostgreSQL container"
	@echo "  make db-shell      - Open PostgreSQL shell"
	@echo "  make db-clean      - Remove database volumes (⚠️  destructive)"
	@echo ""
	@echo "Migrations:"
	@echo "  make migrate       - Generate and apply migrations"
	@echo "  make migrate-up    - Apply pending migrations"
	@echo "  make migrate-down  - Rollback last migration"
	@echo ""
	@echo "Data:"
	@echo "  make load-data     - Load MovieLens dataset"
	@echo ""
	@echo "Development:"
	@echo "  make start         - Start FastAPI dev server"
	@echo "  make test          - Run tests"
	@echo "  make clean         - Clean Python cache files"
	@echo ""

setup:
	@echo "Running automated setup..."
	@bash setup.sh

install:
	@echo "Installing Python dependencies..."
	@pip install --upgrade pip
	@pip install -r requirements.txt

db-start:
	@echo "Starting PostgreSQL..."
	@docker-compose up -d
	@echo "Waiting for PostgreSQL to be ready..."
	@sleep 3
	@docker-compose exec postgres pg_isready -U movierec_user -d movierec

db-stop:
	@echo "Stopping PostgreSQL..."
	@docker-compose down

db-restart:
	@echo "Restarting PostgreSQL..."
	@docker-compose restart

db-shell:
	@docker-compose exec postgres psql -U movierec_user -d movierec

db-clean:
	@echo "⚠️  This will delete all database data!"
	@read -p "Are you sure? [y/N] " -n 1 -r; \
	echo; \
	if [[ $$REPLY =~ ^[Yy]$$ ]]; then \
		docker-compose down -v; \
		echo "Database volumes removed"; \
	fi

migrate:
	@echo "Generating migration..."
	@alembic revision --autogenerate -m "Auto-generated migration"
	@echo "Applying migrations..."
	@alembic upgrade head

migrate-up:
	@echo "Applying pending migrations..."
	@alembic upgrade head

migrate-down:
	@echo "Rolling back last migration..."
	@alembic downgrade -1

load-data:
	@echo "Loading MovieLens 100K dataset..."
	@python scripts/load_movielens.py

start:
	@echo "Starting FastAPI development server..."
	@uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

test:
	@echo "Running tests..."
	@pytest

clean:
	@echo "Cleaning Python cache files..."
	@find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	@find . -type f -name "*.pyc" -delete
	@find . -type f -name "*.pyo" -delete
	@find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	@echo "Clean complete"
