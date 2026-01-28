# Getting Started Checklist

Follow these steps to get your MovieRec API up and running!

## ✅ Prerequisites

- [ ] Python 3.11 or higher installed
  ```bash
  python3 --version  # Should be 3.11+
  ```

- [ ] Docker Desktop installed and running
  ```bash
  docker --version
  docker-compose --version
  ```

- [ ] Git installed (for version control)
  ```bash
  git --version
  ```

---

## 🚀 Setup Steps (Choose One Method)

### Method 1: Automated Setup (Recommended)

- [ ] Run the setup script
  ```bash
  bash setup.sh
  ```

This will automatically:
- Start PostgreSQL container
- Create virtual environment
- Install dependencies
- Set up environment variables
- Run migrations
- Load MovieLens data

### Method 2: Manual Setup (Step-by-Step)

#### Step 1: Start PostgreSQL

- [ ] Start the database container
  ```bash
  docker-compose up -d
  ```

- [ ] Verify it's running
  ```bash
  docker ps
  # Look for "movierec_postgres" container
  ```

- [ ] Check logs (optional)
  ```bash
  docker-compose logs postgres
  ```

#### Step 2: Python Environment

- [ ] Create virtual environment
  ```bash
  python3 -m venv venv
  ```

- [ ] Activate virtual environment
  ```bash
  # macOS/Linux:
  source venv/bin/activate
  
  # Windows (if needed):
  # venv\Scripts\activate
  ```

- [ ] Upgrade pip
  ```bash
  pip install --upgrade pip
  ```

- [ ] Install dependencies
  ```bash
  pip install -r requirements.txt
  ```

#### Step 3: Environment Configuration

- [ ] Create .env file
  ```bash
  cp .env.example .env
  ```

- [ ] Review .env (optional - defaults work for local development)
  ```bash
  cat .env
  ```

#### Step 4: Database Migrations

- [ ] Generate initial migration
  ```bash
  alembic revision --autogenerate -m "Initial migration"
  ```

- [ ] Apply migrations
  ```bash
  alembic upgrade head
  ```

- [ ] Verify migration status
  ```bash
  alembic current
  # Should show current migration
  ```

#### Step 5: Load Dataset

- [ ] Run data loader
  ```bash
  python scripts/load_movielens.py
  ```

- [ ] Verify data loaded
  ```bash
  # Should see:
  # ✓ Loaded 943 users
  # ✓ Loaded 1682 movies
  # ✓ Loaded 100000 ratings
  ```

---

## 🎯 Verification Steps

### 1. Test Database Connection

- [ ] Connect to PostgreSQL
  ```bash
  docker exec -it movierec_postgres psql -U movierec_user -d movierec
  ```

- [ ] Run verification queries
  ```sql
  -- List tables
  \dt
  
  -- Count records
  SELECT COUNT(*) FROM users;    -- Should be 943
  SELECT COUNT(*) FROM movies;   -- Should be 1682
  SELECT COUNT(*) FROM ratings;  -- Should be 100000
  
  -- Exit
  \q
  ```

### 2. Start API Server

- [ ] Ensure virtual environment is active
  ```bash
  source venv/bin/activate  # If not already activated
  ```

- [ ] Start FastAPI server
  ```bash
  uvicorn app.main:app --reload
  ```

- [ ] Look for success message
  ```
  INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
  INFO:     Started reloader process
  ```

### 3. Test API Endpoints

- [ ] Open new terminal and test health endpoint
  ```bash
  curl http://localhost:8000/api/v1/health
  ```
  
  Expected response:
  ```json
  {
    "status": "healthy",
    "service": "MovieRec API",
    "version": "1.0.0"
  }
  ```

- [ ] Test user endpoint
  ```bash
  curl http://localhost:8000/api/v1/users/1
  ```
  
  Expected response:
  ```json
  {
    "id": 1,
    "age": 24,
    "gender": "M",
    "occupation": "technician",
    "zip_code": "85711"
  }
  ```

### 4. Explore API Documentation

- [ ] Open Swagger UI in browser
  ```
  http://localhost:8000/docs
  ```

- [ ] Try interactive API testing
  - Click on an endpoint (e.g., GET /api/v1/users/{user_id})
  - Click "Try it out"
  - Enter user_id: 1
  - Click "Execute"
  - See response below

- [ ] Check ReDoc (alternative documentation)
  ```
  http://localhost:8000/redoc
  ```

---

## 🧪 Optional: Test Database Queries

Connect to database and try these queries:

- [ ] Top 10 most rated movies
  ```sql
  SELECT m.title, COUNT(r.id) as rating_count, 
         AVG(r.rating)::numeric(3,2) as avg_rating
  FROM movies m
  JOIN ratings r ON m.id = r.movie_id
  GROUP BY m.id, m.title
  ORDER BY rating_count DESC
  LIMIT 10;
  ```

- [ ] Find Action movies
  ```sql
  SELECT id, title, genres
  FROM movies
  WHERE 'Action' = ANY(genres)
  LIMIT 5;
  ```

- [ ] User's highest rated movies
  ```sql
  SELECT m.title, r.rating
  FROM ratings r
  JOIN movies m ON r.movie_id = m.id
  WHERE r.user_id = 1 AND r.rating = 5
  LIMIT 5;
  ```

---

## 📚 Next Steps

Now that everything is working:

- [ ] Read through `PROJECT_SUMMARY.md` for architecture overview
- [ ] Review `QUICK_REFERENCE.md` for common commands
- [ ] Check `ARCHITECTURE.md` for system design details
- [ ] Explore the codebase:
  - `app/models/` - Database models
  - `app/api/routes/` - API endpoints
  - `app/crud/` - Database operations
- [ ] Try making a simple change:
  - Add a new endpoint
  - Modify an existing model
  - Create a new migration

---

## 🐛 Troubleshooting

### Database won't start
```bash
# Check if port 5432 is in use
lsof -i :5432

# Stop local PostgreSQL if running
brew services stop postgresql  # macOS

# Restart Docker container
docker-compose restart postgres
```

### Import errors
```bash
# Make sure virtual environment is activated
source venv/bin/activate

# Reinstall dependencies
pip install -r requirements.txt
```

### Migration errors
```bash
# Check migration status
alembic current

# If stuck, reset (⚠️ deletes data)
docker-compose down -v
docker-compose up -d
alembic upgrade head
python scripts/load_movielens.py
```

### API won't start
```bash
# Check if port 8000 is in use
lsof -i :8000

# Kill process using port (if needed)
kill -9 <PID>

# Or use different port
uvicorn app.main:app --reload --port 8001
```

---

## ✨ Success Criteria

You're all set when:

- ✅ PostgreSQL container is running
- ✅ Database has 943 users, 1682 movies, 100000 ratings
- ✅ FastAPI server starts without errors
- ✅ `/health` endpoint returns `{"status": "healthy"}`
- ✅ `/users/1` endpoint returns user data
- ✅ Swagger UI opens at `/docs`

---

## 🎉 Congratulations!

Your MovieRec API is now running! 

**What you've built:**
- ✅ Production-ready FastAPI backend
- ✅ PostgreSQL database with MovieLens data
- ✅ RESTful API with auto-generated docs
- ✅ Database migrations with Alembic
- ✅ Async database operations

**Recommended next steps:**
1. Add more API endpoints (movies, ratings)
2. Implement recommendation algorithms
3. Add authentication (JWT)
4. Write tests (pytest)
5. Deploy to cloud (AWS, GCP, Azure)

---

**Need help?** Check:
- `README.md` - Full documentation
- `QUICK_REFERENCE.md` - Command cheat sheet
- `ARCHITECTURE.md` - System design
- `PROJECT_SUMMARY.md` - Technical decisions

**Happy coding! 🚀**
