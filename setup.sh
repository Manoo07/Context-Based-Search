#!/bin/bash

# MovieRec API Setup Script
# This script automates the initial setup process

set -e  # Exit on error

echo "=========================================="
echo "MovieRec API - Automated Setup"
echo "=========================================="
echo ""

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Check if Python 3.11+ is installed
echo "Checking Python version..."
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}❌ Python 3 is not installed${NC}"
    exit 1
fi

PYTHON_VERSION=$(python3 --version | cut -d' ' -f2 | cut -d'.' -f1,2)
echo -e "${GREEN}✓${NC} Python $PYTHON_VERSION found"

# Check if Docker is installed
echo "Checking Docker..."
if ! command -v docker &> /dev/null; then
    echo -e "${RED}❌ Docker is not installed${NC}"
    exit 1
fi
echo -e "${GREEN}✓${NC} Docker found"

# Check if Docker Compose is installed
echo "Checking Docker Compose..."
if ! command -v docker-compose &> /dev/null; then
    echo -e "${RED}❌ Docker Compose is not installed${NC}"
    exit 1
fi
echo -e "${GREEN}✓${NC} Docker Compose found"

echo ""
echo "=========================================="
echo "Step 1: Setting up PostgreSQL"
echo "=========================================="

# Start Docker container
echo "Starting PostgreSQL container..."
docker-compose up -d

echo "Waiting for PostgreSQL to be ready..."
sleep 5

# Wait for PostgreSQL to be healthy
until docker-compose exec -T postgres pg_isready -U movierec_user -d movierec &> /dev/null; do
    echo "Waiting for database..."
    sleep 2
done

echo -e "${GREEN}✓${NC} PostgreSQL is running and healthy"

echo ""
echo "=========================================="
echo "Step 2: Setting up Python environment"
echo "=========================================="

# Create virtual environment
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
    echo -e "${GREEN}✓${NC} Virtual environment created"
else
    echo -e "${YELLOW}⚠${NC} Virtual environment already exists"
fi

# Activate virtual environment and install dependencies
echo "Installing Python dependencies..."
source venv/bin/activate
pip install --upgrade pip --quiet
pip install -r requirements.txt --quiet
echo -e "${GREEN}✓${NC} Dependencies installed"

echo ""
echo "=========================================="
echo "Step 3: Setting up environment variables"
echo "=========================================="

if [ ! -f ".env" ]; then
    cp .env.example .env
    echo -e "${GREEN}✓${NC} .env file created from template"
else
    echo -e "${YELLOW}⚠${NC} .env file already exists"
fi

echo ""
echo "=========================================="
echo "Step 4: Running database migrations"
echo "=========================================="

# Generate initial migration
if [ ! -d "migrations/versions" ] || [ -z "$(ls -A migrations/versions)" ]; then
    echo "Generating initial migration..."
    alembic revision --autogenerate -m "Initial migration with users, movies, and ratings"
    echo -e "${GREEN}✓${NC} Migration generated"
else
    echo -e "${YELLOW}⚠${NC} Migrations already exist"
fi

# Apply migrations
echo "Applying migrations..."
alembic upgrade head
echo -e "${GREEN}✓${NC} Migrations applied"

echo ""
echo "=========================================="
echo "Step 5: Loading MovieLens data"
echo "=========================================="

if [ ! -d "ml-100k" ]; then
    echo -e "${RED}❌ ml-100k directory not found${NC}"
    echo "Please ensure the MovieLens 100K dataset is in the ml-100k directory"
    exit 1
fi

echo "Loading MovieLens 100K dataset..."
python scripts/load_movielens.py

echo ""
echo "=========================================="
echo "✓ Setup Complete!"
echo "=========================================="
echo ""
echo "To start the API server:"
echo -e "  ${GREEN}source venv/bin/activate${NC}"
echo -e "  ${GREEN}uvicorn app.main:app --reload${NC}"
echo ""
echo "Then visit:"
echo "  • API: http://localhost:8000"
echo "  • Docs: http://localhost:8000/docs"
echo "  • Health: http://localhost:8000/api/v1/health"
echo ""
echo "To stop PostgreSQL:"
echo -e "  ${YELLOW}docker-compose down${NC}"
echo ""
