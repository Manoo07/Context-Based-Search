# Quick Reference Guide

## 🚀 Getting Started (First Time)

```bash
# 1. Clone and navigate
cd Backend

# 2. Run automated setup
bash setup.sh

# Or use Make
make setup

# 3. Start API server
source venv/bin/activate
uvicorn app.main:app --reload
```

Visit: http://localhost:8000/docs

---

## 📋 Daily Commands

### Start Development

```bash
# Start database
docker-compose up -d
# or
make db-start

# Activate environment
source venv/bin/activate

# Start API
uvicorn app.main:app --reload
# or
make start
```

### Stop Development

```bash
# Stop API: Ctrl+C

# Stop database
docker-compose down
# or
make db-stop
```

---

## 🗄️ Database Commands

```bash
# Connect to database
docker exec -it movierec_postgres psql -U movierec_user -d movierec
# or
make db-shell

# Inside psql:
\dt                           # List tables
\d users                      # Describe users table
SELECT COUNT(*) FROM users;   # Count users
\q                           # Exit

# Restart database
make db-restart

# Reset database (⚠️ deletes all data)
docker-compose down -v
docker-compose up -d
alembic upgrade head
python scripts/load_movielens.py
```

---

## 🔄 Migrations

```bash
# Create new migration (after model changes)
alembic revision --autogenerate -m "Description of change"

# Apply migrations
alembic upgrade head
# or
make migrate-up

# Rollback last migration
alembic downgrade -1
# or
make migrate-down

# Check current migration
alembic current

# View migration history
alembic history
```

---

## 📊 Load Data

```bash
# Load MovieLens dataset
python scripts/load_movielens.py
# or
make load-data

# Reload data (idempotent - safe to re-run)
python scripts/load_movielens.py
```

---

## 🧪 Testing API

### Using cURL

```bash
# Health check
curl http://localhost:8000/api/v1/health

# Get user
curl http://localhost:8000/api/v1/users/1

# Pretty JSON with jq
curl http://localhost:8000/api/v1/users/1 | jq
```

### Using Browser
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

---

## 🔍 Useful SQL Queries

```sql
-- Connect first: make db-shell

-- Data counts
SELECT 'users' as table, COUNT(*) FROM users
UNION ALL
SELECT 'movies', COUNT(*) FROM movies
UNION ALL
SELECT 'ratings', COUNT(*) FROM ratings;

-- Top 10 rated movies
SELECT m.title, COUNT(r.id) as count, AVG(r.rating)::numeric(3,2) as avg
FROM movies m
JOIN ratings r ON m.id = r.movie_id
GROUP BY m.id, m.title
ORDER BY count DESC
LIMIT 10;

-- Find Action movies
SELECT id, title, genres
FROM movies
WHERE 'Action' = ANY(genres)
LIMIT 10;

-- User's top-rated movies
SELECT m.title, r.rating, r.timestamp
FROM ratings r
JOIN movies m ON r.movie_id = m.id
WHERE r.user_id = 1 AND r.rating >= 4
ORDER BY r.rating DESC, r.timestamp DESC;

-- Average rating by genre
SELECT 
    UNNEST(m.genres) as genre,
    COUNT(r.id) as ratings,
    AVG(r.rating)::numeric(3,2) as avg_rating
FROM movies m
JOIN ratings r ON m.id = r.movie_id
GROUP BY genre
ORDER BY avg_rating DESC;
```

---

## 🐛 Troubleshooting

### Database won't start
```bash
docker-compose logs postgres
docker-compose restart postgres
```

### Port 5432 already in use
```bash
# Find process
lsof -i :5432

# Stop local PostgreSQL (macOS)
brew services stop postgresql
```

### Migration errors
```bash
# Check status
alembic current

# Reset (⚠️ destructive)
docker-compose down -v
docker-compose up -d
alembic upgrade head
```

### Import errors
```bash
# Ensure virtual environment is active
source venv/bin/activate

# Reinstall dependencies
pip install -r requirements.txt
```

---

## 📦 Package Management

```bash
# Add new package
pip install package-name

# Update requirements.txt
pip freeze > requirements.txt

# Install from requirements.txt
pip install -r requirements.txt
```

---

## 🧹 Cleanup

```bash
# Clean Python cache
make clean

# Remove database volumes (⚠️ deletes data)
docker-compose down -v

# Full reset
docker-compose down -v
rm -rf venv
rm -rf migrations/versions/*
# Then run: make setup
```

---

## 🔧 Environment Variables

Edit `.env` file:

```bash
# Database
DATABASE_URL=postgresql+asyncpg://user:pass@host:port/db

# API
API_V1_PREFIX=/api/v1
PROJECT_NAME="MovieRec API"
DEBUG=True
```

---

## 📚 Project Structure Quick Reference

```
Backend/
├── app/
│   ├── main.py              # FastAPI app
│   ├── core/
│   │   ├── config.py        # Settings
│   │   └── database.py      # DB connection
│   ├── models/              # SQLAlchemy models
│   ├── schemas/             # Pydantic schemas
│   ├── crud/                # Database operations
│   └── api/routes/          # API endpoints
├── scripts/
│   └── load_movielens.py    # Data loader
├── migrations/              # Alembic migrations
├── docker-compose.yml       # PostgreSQL setup
└── requirements.txt         # Dependencies
```

---

## 🎯 Next Steps Checklist

- [ ] Explore API at http://localhost:8000/docs
- [ ] Run sample SQL queries
- [ ] Make a schema change and create migration
- [ ] Add a new API endpoint
- [ ] Implement recommendation algorithm
- [ ] Add tests
- [ ] Set up CI/CD

---

## 💡 Tips

- Always activate virtual environment before running Python commands
- Use `make help` to see all available commands
- Check logs: `docker-compose logs -f postgres`
- API docs auto-update when you add endpoints
- Migrations are idempotent - safe to re-run
- Data loader is idempotent - safe to re-run

---

**Happy coding! 🚀**
