# MovieRec API - Movie Recommendation System Backend

A production-ready backend foundation for a movie recommendation system using Python, FastAPI, PostgreSQL, and Elasticsearch, loaded with the MovieLens 100K dataset.

## ✨ Features

- **🎬 Movie Search:** Elasticsearch-powered full-text search with genre filtering
- **👤 User Context:** Personalized user profiles based on rating history
- **🎯 Personalized Re-Ranking:** Rule-based search personalization with explainability
- **📊 Comprehensive API:** RESTful endpoints for movies, users, ratings, and search
- **🔍 Comparison Tools:** Side-by-side comparison of personalized vs unpersonalized results
- **📚 Rich Documentation:** Swagger UI, detailed guides, and quick references

## 📋 Tech Stack

- **Python 3.14+** - Latest Python features
- **FastAPI 0.128+** - High-performance async web framework
- **PostgreSQL 16** - Production database (Dockerized)
- **Elasticsearch 8.11** - Full-text search engine (Dockerized)
- **SQLAlchemy 2.0** - Modern async ORM
- **Alembic** - Database migrations
- **asyncpg** - Async PostgreSQL driver (high performance)
- **psycopg3** - Modern PostgreSQL adapter

## 🏗️ Project Structure

```
Backend/
├── app/
│   ├── main.py              # FastAPI application entry point
│   ├── core/
│   │   ├── config.py        # Settings & environment variables
│   │   ├── database.py      # Database connection & session management
│   │   ├── elasticsearch.py # Elasticsearch client setup
│   │   └── cache.py         # In-memory cache for user contexts
│   ├── models/
│   │   ├── user.py          # User SQLAlchemy model
│   │   ├── movie.py         # Movie SQLAlchemy model (with ARRAY genres)
│   │   └── rating.py        # Rating SQLAlchemy model
│   ├── schemas/
│   │   ├── user.py          # User Pydantic schemas
│   │   ├── movie.py         # Movie Pydantic schemas
│   │   ├── rating.py        # Rating Pydantic schemas
│   │   └── user_context.py  # User context schemas
│   ├── crud/
│   │   ├── user.py          # User CRUD operations
│   │   ├── movie.py         # Movie CRUD operations
│   │   └── rating.py        # Rating CRUD operations
│   ├── services/
│   │   ├── user_context.py  # User context computation service
│   │   └── reranker.py      # Rule-based re-ranking service
│   ├── search/
│   │   ├── mappings.py      # Elasticsearch index mappings
│   │   └── service.py       # Movie search service
│   └── api/
│       └── routes/
│           ├── health.py    # Health check & user endpoints
│           ├── movies.py    # Movie endpoints
│           ├── ratings.py   # Rating endpoints
│           └── search.py    # Search endpoints (personalized & unpersonalized)
├── scripts/
│   ├── load_movielens.py    # MovieLens data loader script
│   ├── index_movies.py      # Elasticsearch indexing script
│   ├── test_search.py       # Search testing script
│   ├── test_user_context.py # User context testing script
│   └── test_personalized_search.py  # Personalized search testing
├── migrations/
│   ├── env.py               # Alembic environment configuration
│   └── versions/            # Migration files (auto-generated)
├── ml-100k/                 # MovieLens 100K dataset
├── docker-compose.yml       # PostgreSQL Docker setup
├── alembic.ini             # Alembic configuration
├── requirements.txt        # Python dependencies
├── .env.example            # Environment variables template
└── README.md               # This file
```

## 🚀 Quick Start

### Prerequisites

- Python 3.11 or higher
- Docker & Docker Compose
- Git

### 1. Start PostgreSQL Database

```bash
# Start PostgreSQL container
docker-compose up -d

# Verify container is running
docker ps

# Check database health
docker-compose logs postgres
```

The database will be available at `localhost:5432` with credentials:
- **Database:** `movierec`
- **User:** `movierec_user`
- **Password:** `movierec_password`

### 2. Set Up Python Environment

```bash
# Create virtual environment
python3 -m venv venv

# Activate virtual environment
# On macOS/Linux:
source venv/bin/activate
# On Windows:
# venv\Scripts\activate

# Install dependencies
pip install --upgrade pip
pip install -r requirements.txt
```

### 3. Configure Environment Variables

```bash
# Copy example environment file
cp .env.example .env

# Edit .env if needed (default values work for local development)
```

### 4. Run Database Migrations

```bash
# Generate initial migration from models
alembic revision --autogenerate -m "Initial migration with users, movies, and ratings"

# Apply migrations to database
alembic upgrade head

# Verify migration status
alembic current
```

**Common Alembic Commands:**
```bash
alembic history              # View migration history
alembic downgrade -1         # Rollback one migration
alembic upgrade head         # Apply all pending migrations
```

### 5. Load MovieLens 100K Dataset

```bash
# Run the data loader script
python scripts/load_movielens.py
```

**Expected Output:**
```
==================================================
MovieLens 100K Data Loader
==================================================
Loading users...
✓ Loaded 943 users
Loading movies...
✓ Loaded 1682 movies
Loading ratings...
Inserting 100000 ratings in batches...
  Progress: 20000/100000 ratings
  Progress: 40000/100000 ratings
  Progress: 60000/100000 ratings
  Progress: 80000/100000 ratings
  Progress: 100000/100000 ratings
✓ Loaded 100000 ratings

==================================================
Data Verification
==================================================
Users in database:   943
Movies in database:  1682
Ratings in database: 100000
==================================================

✓ Data loading completed successfully!
```

### 6. Index Movies in Elasticsearch

```bash
# Run the Elasticsearch indexing script
python scripts/index_movies.py
```

**Expected Output:**
```
Starting movie indexing to Elasticsearch...
✓ Successfully indexed 1682 movies
✓ Indexing completed
```

### 7. Start FastAPI Server

```bash
# Run development server with auto-reload
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Or for production (no reload):
# uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

The API will be available at `http://localhost:8000`

### 8. Access API Documentation

- **Swagger UI:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc
- **OpenAPI JSON:** http://localhost:8000/openapi.json

## 🧪 Verify Installation

### Test Health Endpoint

```bash
curl http://localhost:8000/api/v1/health
```

**Expected Response:**
```json
{
  "status": "healthy",
  "service": "MovieRec API",
  "version": "1.0.0"
}
```

### Test User Endpoint

```bash
curl http://localhost:8000/api/v1/users/1
```

**Expected Response:**
```json
{
  "id": 1,
  "age": 24,
  "gender": "M",
  "occupation": "technician",
  "zip_code": "85711"
}
```

### Test Search Endpoint

```bash
curl "http://localhost:8000/api/v1/search?q=space%20action&size=5"
```

**Expected Response:**
```json
{
  "query": "space action",
  "total": 5,
  "is_personalized": false,
  "results": [
    {
      "movie_id": 50,
      "title": "Star Wars (1977)",
      "genres": ["Action", "Adventure", "Sci-Fi"],
      "relevance_score": 15.42
    }
  ]
}
```

### Test Personalized Search

```bash
curl "http://localhost:8000/api/v1/search/personalized?user_id=42&q=space%20action&size=5"
```

**Expected Response:**
```json
{
  "query": "space action",
  "user_id": 42,
  "is_personalized": true,
  "message": "Results personalized for user 42 based on top genres: Action, Comedy, Drama",
  "results": [
    {
      "movie": {...},
      "final_score": 0.800,
      "signals": {
        "es_relevance": 1.000,
        "genre_match": 0.333,
        "recent_similarity": 1.000,
        "popularity": 1.000
      }
    }
  ]
}
```

## 🎯 Personalized Search

The system includes **rule-based re-ranking** to personalize search results based on user preferences.

### Quick Example

```bash
# Get personalized results for User #42
curl "http://localhost:8000/api/v1/search/personalized?user_id=42&q=action"

# Compare unpersonalized vs personalized
curl "http://localhost:8000/api/v1/search/compare?user_id=42&q=action"
```

### How It Works

1. **Elasticsearch Search:** Retrieves 50-100 candidate movies based on text relevance
2. **User Context:** Fetches user's top genres, recent likes, and activity level
3. **Re-Ranking:** Combines 4 signals with weighted formula:
   - **ES Relevance (50%):** Text match quality
   - **Genre Match (30%):** Overlap with user's favorite genres
   - **Recent Similarity (10%):** Similarity to recently liked movies
   - **Popularity (10%):** Movie popularity (rating count)
4. **Results:** Returns top N movies with personalized scores and explanations

### Formula

```
final_score = 0.5 × ES + 0.3 × Genre + 0.1 × Recent + 0.1 × Popularity
```

### Example: Different Users, Same Query

**User #42 (loves Action/Comedy)** searching "action":
```
1. Last Action Hero (Action, Comedy) - Score: 0.56
2. Get Shorty (Comedy, Crime) - Score: 0.50
```

**User #13 (loves Drama/Romance)** searching "action":
```
1. Empire Strikes Back (Action, Drama) - Score: 0.52
2. Titanic (Drama, Romance) - Score: 0.42
```

**Key Insight:** Same query, different personalized rankings!

### Test Personalization

```bash
# Run comprehensive tests
python scripts/test_personalized_search.py
```

### Documentation

- **Full Guide:** [PERSONALIZED_SEARCH.md](PERSONALIZED_SEARCH.md)
- **Quick Reference:** [PERSONALIZED_SEARCH_QUICKSTART.md](PERSONALIZED_SEARCH_QUICKSTART.md)
- **User Context:** [USER_CONTEXT.md](USER_CONTEXT.md)
- **Search Architecture:** [SEARCH_ENGINE.md](SEARCH_ENGINE.md)

## 🗄️ Database Schema

### Users Table
```sql
CREATE TABLE users (
    id INTEGER PRIMARY KEY,
    age INTEGER NOT NULL,
    gender VARCHAR(1) NOT NULL,
    occupation VARCHAR(50) NOT NULL,
    zip_code VARCHAR(10) NOT NULL
);
```

### Movies Table
```sql
CREATE TABLE movies (
    id INTEGER PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    release_date DATE,
    imdb_url TEXT,
    genres TEXT[] NOT NULL  -- PostgreSQL array type
);
```

### Ratings Table
```sql
CREATE TABLE ratings (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    movie_id INTEGER NOT NULL REFERENCES movies(id) ON DELETE CASCADE,
    rating INTEGER NOT NULL CHECK (rating >= 1 AND rating <= 5),
    timestamp BIGINT NOT NULL,
    UNIQUE (user_id, movie_id)
);
```

## 🔍 Sample Database Queries

Connect to PostgreSQL:
```bash
docker exec -it movierec_postgres psql -U movierec_user -d movierec
```

### Verify Data Counts
```sql
SELECT 'users' as table_name, COUNT(*) FROM users
UNION ALL
SELECT 'movies', COUNT(*) FROM movies
UNION ALL
SELECT 'ratings', COUNT(*) FROM ratings;
```

### Top 10 Most Rated Movies
```sql
SELECT m.title, COUNT(r.id) as rating_count, AVG(r.rating)::numeric(3,2) as avg_rating
FROM movies m
JOIN ratings r ON m.id = r.movie_id
GROUP BY m.id, m.title
ORDER BY rating_count DESC
LIMIT 10;
```

### Find Action Movies
```sql
SELECT id, title, genres
FROM movies
WHERE 'Action' = ANY(genres)
LIMIT 10;
```

### User's Highest Rated Movies
```sql
SELECT m.title, r.rating, m.genres
FROM ratings r
JOIN movies m ON r.movie_id = m.id
WHERE r.user_id = 1 AND r.rating = 5
ORDER BY r.timestamp DESC;
```

### Average Rating by Genre
```sql
SELECT 
    UNNEST(m.genres) as genre,
    COUNT(r.id) as rating_count,
    AVG(r.rating)::numeric(3,2) as avg_rating
FROM movies m
JOIN ratings r ON m.id = r.movie_id
GROUP BY genre
ORDER BY avg_rating DESC;
```

## 🏗️ Design Decisions

### Why asyncpg over psycopg?

**Choice: asyncpg for FastAPI + psycopg2 for Alembic**

- **asyncpg**: Pure async PostgreSQL driver with superior performance for async operations
  - Native async/await support (no thread pool overhead)
  - Better integration with FastAPI's async endpoints
  - Up to 3x faster than psycopg for async workloads
  
- **psycopg2-binary**: Used only for Alembic migrations (synchronous operations)
  - Mature ecosystem for migration tools
  - Alembic doesn't benefit from async operations

### Why PostgreSQL ARRAY for Genres?

**Choice: PostgreSQL ARRAY type instead of normalized many-to-many table**

Reasons:
1. **Fixed genre set**: MovieLens has only 19 genres (stable schema)
2. **Recommendation workloads**: ML models need all genres at once (no joins)
3. **Query simplicity**: `WHERE 'Action' = ANY(genres)` with GIN indexes
4. **Serialization**: Easy to convert to JSON for APIs and ML pipelines
5. **Performance**: Single table scan vs. complex joins

Trade-off: Less flexible if genres change frequently (not a concern here)

### Database Indexes

Strategic indexes for recommendation queries:

1. **users.occupation, users.age** - User segmentation
2. **movies.title** - Search functionality
3. **movies.genres (GIN)** - Fast array searches
4. **ratings (user_id, movie_id)** - Composite index for user ratings
5. **ratings (movie_id, rating)** - Movie popularity queries

## 📦 API Endpoints

### Current Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Root endpoint with API info |
| GET | `/api/v1/health` | Health check |
| GET | `/api/v1/users/{user_id}` | Get user by ID |

### Future Endpoints (Recommended)

```python
# Movies
GET    /api/v1/movies              # List movies with pagination
GET    /api/v1/movies/{movie_id}   # Get movie details
GET    /api/v1/movies/search       # Search movies by title/genre

# Ratings
GET    /api/v1/ratings/user/{user_id}      # User's ratings
GET    /api/v1/ratings/movie/{movie_id}    # Movie's ratings
POST   /api/v1/ratings                     # Create rating

# Recommendations
GET    /api/v1/recommendations/{user_id}   # Get recommendations for user
POST   /api/v1/recommendations/similar     # Similar movies
```

## 🧪 Testing

### Manual Testing with cURL

```bash
# Health check
curl http://localhost:8000/api/v1/health

# Get user
curl http://localhost:8000/api/v1/users/1

# Interactive API testing
# Visit http://localhost:8000/docs
```

### Database Testing

```bash
# Connect to database
docker exec -it movierec_postgres psql -U movierec_user -d movierec

# Run test queries
\dt                     # List tables
SELECT COUNT(*) FROM users;
SELECT COUNT(*) FROM movies;
SELECT COUNT(*) FROM ratings;
```

## 🛠️ Development Workflow

### Making Schema Changes

1. **Update models** in `app/models/`
2. **Generate migration**: `alembic revision --autogenerate -m "Description"`
3. **Review migration** in `migrations/versions/`
4. **Apply migration**: `alembic upgrade head`

### Adding New Endpoints

1. Create CRUD operations in `app/crud/`
2. Define Pydantic schemas in `app/schemas/`
3. Add route in `app/api/routes/`
4. Register router in `app/main.py`

## 🐛 Troubleshooting

### Database Connection Issues

```bash
# Check if PostgreSQL is running
docker ps

# View PostgreSQL logs
docker-compose logs postgres

# Restart PostgreSQL
docker-compose restart postgres
```

### Migration Issues

```bash
# Check migration status
alembic current

# View migration history
alembic history

# Reset migrations (⚠️ destructive)
docker-compose down -v  # Remove volumes
docker-compose up -d    # Restart
alembic upgrade head    # Reapply migrations
```

### Data Loading Issues

```bash
# Verify ml-100k directory exists
ls -la ml-100k/

# Check file permissions
chmod +r ml-100k/*

# Re-run loader (idempotent)
python scripts/load_movielens.py
```

## 📊 Dataset Information

**MovieLens 100K Dataset**
- **Users**: 943 users
- **Movies**: 1,682 movies
- **Ratings**: 100,000 ratings
- **Scale**: 1-5 stars
- **Source**: GroupLens Research Project

**Files Used:**
- `u.user` - User demographic information
- `u.item` - Movie information
- `u.data` - Rating data (user-item-rating-timestamp)
- `u.genre` - Genre list

## 🚀 Next Steps (Production)

1. **Authentication**: Add JWT-based auth (e.g., FastAPI-Users)
2. **Recommendation Engine**: Implement collaborative filtering or matrix factorization
3. **Caching**: Add Redis for frequently accessed data
4. **Background Tasks**: Use Celery for ML model training
5. **Monitoring**: Add logging (Sentry), metrics (Prometheus), tracing (Jaeger)
6. **Testing**: Add pytest with test database
7. **CI/CD**: GitHub Actions for testing and deployment
8. **Documentation**: Add more detailed API documentation

## 📚 Resources

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [SQLAlchemy 2.0 Documentation](https://docs.sqlalchemy.org/en/20/)
- [Alembic Tutorial](https://alembic.sqlalchemy.org/en/latest/tutorial.html)
- [PostgreSQL Array Documentation](https://www.postgresql.org/docs/current/arrays.html)
- [MovieLens Dataset](https://grouplens.org/datasets/movielens/)

## 📝 License

This project is for educational purposes. MovieLens 100K dataset is provided by GroupLens Research.

---

**Built with ❤️ for learning production-grade backend development**
