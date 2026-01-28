# System Architecture

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         Client Layer                             │
├─────────────────────────────────────────────────────────────────┤
│  Browser/Mobile App  │  cURL/Postman  │  Other API Clients     │
└────────────────────┬────────────────────────────────────────────┘
                     │
                     │ HTTP/HTTPS (REST API)
                     ▼
┌─────────────────────────────────────────────────────────────────┐
│                      FastAPI Application                         │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │              API Routes (/api/v1/*)                     │   │
│  │  • /health              - Health check                  │   │
│  │  • /users/{id}          - Get user                      │   │
│  │  • [Future endpoints]   - Movies, Ratings, etc.         │   │
│  └────────────────────┬────────────────────────────────────┘   │
│                       │                                          │
│  ┌────────────────────▼────────────────────────────────────┐   │
│  │            Pydantic Schemas (Validation)                │   │
│  │  • Request validation   • Response serialization        │   │
│  └────────────────────┬────────────────────────────────────┘   │
│                       │                                          │
│  ┌────────────────────▼────────────────────────────────────┐   │
│  │           CRUD Operations (Business Logic)              │   │
│  │  • get_user_by_id()    • get_movies()                   │   │
│  │  • create_rating()     • [Future: recommendations]      │   │
│  └────────────────────┬────────────────────────────────────┘   │
│                       │                                          │
│  ┌────────────────────▼────────────────────────────────────┐   │
│  │         SQLAlchemy ORM (Data Access Layer)              │   │
│  │  • User Model          • Movie Model                    │   │
│  │  • Rating Model        • Relationships                  │   │
│  └────────────────────┬────────────────────────────────────┘   │
│                       │                                          │
│  ┌────────────────────▼────────────────────────────────────┐   │
│  │        Database Session Management (asyncpg)            │   │
│  │  • Connection pooling  • Transaction management         │   │
│  │  • Async operations    • Session injection              │   │
│  └────────────────────┬────────────────────────────────────┘   │
│                       │                                          │
└───────────────────────┼──────────────────────────────────────────┘
                        │
                        │ asyncpg (async) / psycopg2 (migrations)
                        ▼
┌─────────────────────────────────────────────────────────────────┐
│                   PostgreSQL Database (Docker)                   │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐            │
│  │    users    │  │   movies    │  │   ratings   │            │
│  ├─────────────┤  ├─────────────┤  ├─────────────┤            │
│  │ id (PK)     │  │ id (PK)     │  │ id (PK)     │            │
│  │ age         │  │ title       │  │ user_id(FK) │            │
│  │ gender      │  │ release_date│  │ movie_id(FK)│            │
│  │ occupation  │  │ imdb_url    │  │ rating      │            │
│  │ zip_code    │  │ genres[]    │  │ timestamp   │            │
│  └─────────────┘  └─────────────┘  └─────────────┘            │
│                                                                   │
│  Indexes:                                                        │
│  • users: id, occupation, age                                   │
│  • movies: id, title, genres (GIN)                              │
│  • ratings: id, (user_id, movie_id), (movie_id, rating)        │
│                                                                   │
└─────────────────────────────────────────────────────────────────┘
```

## Request Flow

```
1. Client Request
   ↓
2. FastAPI Router (route matching)
   ↓
3. Pydantic Validation (request validation)
   ↓
4. Dependency Injection (DB session)
   ↓
5. CRUD Operation (business logic)
   ↓
6. SQLAlchemy Query (ORM → SQL)
   ↓
7. asyncpg (async database driver)
   ↓
8. PostgreSQL (execute query)
   ↓
9. Result Processing (ORM models)
   ↓
10. Pydantic Serialization (response model)
    ↓
11. JSON Response (to client)
```

## Component Interactions

```
┌───────────────────────────────────────────────────────────────┐
│                     Configuration Layer                        │
├───────────────────────────────────────────────────────────────┤
│                                                                 │
│  app/core/config.py                                            │
│  ┌──────────────────────────────────────────────────────┐    │
│  │  Settings (Pydantic BaseSettings)                     │    │
│  │  • DATABASE_URL    • API_V1_PREFIX                    │    │
│  │  • PROJECT_NAME    • DEBUG                            │    │
│  │  • DB_POOL_SIZE    • DB_MAX_OVERFLOW                  │    │
│  └──────────────────────────────────────────────────────┘    │
│                           ▲                                    │
│                           │ reads .env                         │
│                           │                                    │
│  .env file  ──────────────┘                                   │
│                                                                 │
└────────────────────────────┬──────────────────────────────────┘
                             │ used by
                             ▼
┌───────────────────────────────────────────────────────────────┐
│                     Database Layer                             │
├───────────────────────────────────────────────────────────────┤
│                                                                 │
│  app/core/database.py                                          │
│  ┌──────────────────────────────────────────────────────┐    │
│  │  create_async_engine()                                │    │
│  │  • Connection pool configuration                      │    │
│  │  • Echo SQL queries (DEBUG mode)                      │    │
│  └──────────────────┬───────────────────────────────────┘    │
│                     │                                          │
│  ┌──────────────────▼───────────────────────────────────┐    │
│  │  AsyncSessionLocal (session factory)                  │    │
│  │  • Session creation   • Transaction management        │    │
│  └──────────────────┬───────────────────────────────────┘    │
│                     │                                          │
│  ┌──────────────────▼───────────────────────────────────┐    │
│  │  get_db() - Dependency Injection                      │    │
│  │  • Yields session to routes                           │    │
│  │  • Auto-commit on success                             │    │
│  │  • Auto-rollback on error                             │    │
│  └───────────────────────────────────────────────────────┘    │
│                                                                 │
└────────────────────────────┬──────────────────────────────────┘
                             │ provides sessions to
                             ▼
┌───────────────────────────────────────────────────────────────┐
│                        Model Layer                             │
├───────────────────────────────────────────────────────────────┤
│                                                                 │
│  app/models/                                                   │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐       │
│  │  user.py     │  │  movie.py    │  │  rating.py   │       │
│  ├──────────────┤  ├──────────────┤  ├──────────────┤       │
│  │ User class   │  │ Movie class  │  │ Rating class │       │
│  │ (SQLAlchemy) │  │ (SQLAlchemy) │  │ (SQLAlchemy) │       │
│  │              │  │              │  │              │       │
│  │ • Columns    │  │ • Columns    │  │ • Columns    │       │
│  │ • Indexes    │  │ • Indexes    │  │ • FK refs    │       │
│  │ • __repr__   │  │ • __repr__   │  │ • Constraints│       │
│  └──────────────┘  └──────────────┘  └──────────────┘       │
│                                                                 │
│  All inherit from: Base (declarative_base)                    │
│                                                                 │
└────────────────────────────┬──────────────────────────────────┘
                             │ used by
                             ▼
┌───────────────────────────────────────────────────────────────┐
│                        CRUD Layer                              │
├───────────────────────────────────────────────────────────────┤
│                                                                 │
│  app/crud/                                                     │
│  ┌──────────────────────────────────────────────────────┐    │
│  │  user.py                                              │    │
│  │  • get_user_by_id(db, user_id)                        │    │
│  │  • get_users(db, skip, limit)                         │    │
│  │                                                        │    │
│  │  [Future]                                             │    │
│  │  • movie.py - Movie operations                        │    │
│  │  • rating.py - Rating operations                      │    │
│  └──────────────────────────────────────────────────────┘    │
│                                                                 │
└────────────────────────────┬──────────────────────────────────┘
                             │ called by
                             ▼
┌───────────────────────────────────────────────────────────────┐
│                        API Layer                               │
├───────────────────────────────────────────────────────────────┤
│                                                                 │
│  app/api/routes/health.py                                     │
│  ┌──────────────────────────────────────────────────────┐    │
│  │  @router.get("/health")                               │    │
│  │  async def health_check()                             │    │
│  │                                                        │    │
│  │  @router.get("/users/{user_id}")                      │    │
│  │  async def get_user(                                  │    │
│  │      user_id: int,                                    │    │
│  │      db: AsyncSession = Depends(get_db)               │    │
│  │  )                                                     │    │
│  └──────────────────────────────────────────────────────┘    │
│                                                                 │
└────────────────────────────┬──────────────────────────────────┘
                             │ registered in
                             ▼
┌───────────────────────────────────────────────────────────────┐
│                     Application Entry                          │
├───────────────────────────────────────────────────────────────┤
│                                                                 │
│  app/main.py                                                   │
│  ┌──────────────────────────────────────────────────────┐    │
│  │  app = FastAPI(title="MovieRec API")                  │    │
│  │                                                        │    │
│  │  app.include_router(                                  │    │
│  │      health.router,                                   │    │
│  │      prefix="/api/v1",                                │    │
│  │      tags=["health"]                                  │    │
│  │  )                                                     │    │
│  │                                                        │    │
│  │  @app.get("/") - Root endpoint                        │    │
│  └──────────────────────────────────────────────────────┘    │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

## Data Loading Architecture

```
┌───────────────────────────────────────────────────────────────┐
│              MovieLens Data Files (ml-100k/)                   │
├───────────────────────────────────────────────────────────────┤
│  u.user   │  u.item   │  u.data   │  u.genre                  │
│  (users)  │  (movies) │  (ratings)│  (genres)                 │
└─────┬─────────┬──────────┬──────────┬──────────────────────────┘
      │         │          │          │
      │         │          │          │ parsed by
      ▼         ▼          ▼          ▼
┌─────────────────────────────────────────────────────────────────┐
│           scripts/load_movielens.py                              │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  1. Read Files                                                   │
│     ├─ load_users()    - Parse u.user (pipe-delimited)          │
│     ├─ load_movies()   - Parse u.item (pipe + 19 genre bits)    │
│     └─ load_ratings()  - Parse u.data (tab-delimited)           │
│                                                                   │
│  2. Transform Data                                               │
│     ├─ parse_date()    - Convert DD-Mon-YYYY to date            │
│     └─ parse_genres()  - Convert binary bits to genre names     │
│                                                                   │
│  3. Load to Database (Batch Inserts)                            │
│     ├─ Batch size: 500-5000 records                             │
│     ├─ ON CONFLICT DO NOTHING (idempotent)                      │
│     └─ Respect FK dependencies (users → movies → ratings)       │
│                                                                   │
│  4. Verify Data                                                  │
│     └─ verify_data()   - Count and sample records               │
│                                                                   │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             │ inserts via SQLAlchemy
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                     PostgreSQL Database                          │
└─────────────────────────────────────────────────────────────────┘
```

## Migration System

```
┌───────────────────────────────────────────────────────────────┐
│                    Alembic Configuration                        │
├───────────────────────────────────────────────────────────────┤
│                                                                  │
│  alembic.ini                 migrations/env.py                 │
│  ┌────────────────────┐     ┌────────────────────┐            │
│  │ • Database URL     │────▶│ • Import models    │            │
│  │ • Script location  │     │ • Set metadata     │            │
│  │ • Logging config   │     │ • Run migrations   │            │
│  └────────────────────┘     └────────────────────┘            │
│                                                                  │
└────────────────────────────┬───────────────────────────────────┘
                             │
                             ▼
┌───────────────────────────────────────────────────────────────┐
│                    Migration Workflow                          │
├───────────────────────────────────────────────────────────────┤
│                                                                  │
│  1. Model Changes                                              │
│     └─ Edit app/models/*.py                                    │
│                                                                  │
│  2. Generate Migration                                         │
│     └─ alembic revision --autogenerate -m "message"           │
│        • Compares models vs database schema                    │
│        • Generates upgrade() and downgrade() functions         │
│        • Creates file: migrations/versions/XXXX_message.py    │
│                                                                  │
│  3. Review Migration                                           │
│     └─ Manually check generated SQL                           │
│                                                                  │
│  4. Apply Migration                                            │
│     └─ alembic upgrade head                                   │
│        • Executes upgrade() functions                          │
│        • Updates alembic_version table                         │
│                                                                  │
│  5. Rollback (if needed)                                       │
│     └─ alembic downgrade -1                                   │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

## Deployment Architecture (Future)

```
┌─────────────────────────────────────────────────────────────────┐
│                          Load Balancer                           │
│                         (Nginx/CloudFlare)                       │
└────────────────┬────────────────────────────────────────────────┘
                 │
    ┌────────────┴────────────┬────────────┐
    │                         │            │
    ▼                         ▼            ▼
┌─────────┐             ┌─────────┐   ┌─────────┐
│ FastAPI │             │ FastAPI │   │ FastAPI │
│ Worker 1│             │ Worker 2│   │ Worker N│
└────┬────┘             └────┬────┘   └────┬────┘
     │                       │             │
     └───────────────────────┴─────────────┘
                      │
                      ▼
              ┌──────────────┐
              │    Redis     │  (Caching Layer)
              └──────────────┘
                      │
                      ▼
         ┌─────────────────────────┐
         │   PostgreSQL Primary    │
         │    (Read/Write)         │
         └────────┬────────────────┘
                  │
         ┌────────┴────────┐
         │                 │
         ▼                 ▼
┌─────────────────┐  ┌─────────────────┐
│  Read Replica 1 │  │  Read Replica 2 │
└─────────────────┘  └─────────────────┘
```

## Security Layers (Future)

```
┌─────────────────────────────────────────────────────────────┐
│ 1. Network Layer                                             │
│    • HTTPS/TLS     • Firewall rules    • VPC/Security Group │
├─────────────────────────────────────────────────────────────┤
│ 2. Authentication                                            │
│    • JWT tokens    • OAuth2           • API keys            │
├─────────────────────────────────────────────────────────────┤
│ 3. Authorization                                             │
│    • Role-based    • Permission checks • Resource ownership  │
├─────────────────────────────────────────────────────────────┤
│ 4. Input Validation                                          │
│    • Pydantic      • SQL injection prevention               │
├─────────────────────────────────────────────────────────────┤
│ 5. Rate Limiting                                             │
│    • Per user      • Per endpoint      • Global limits       │
└─────────────────────────────────────────────────────────────┘
```

---

This architecture is designed for:
- **Scalability**: Async operations, connection pooling, batch processing
- **Maintainability**: Clear separation of concerns, modular design
- **Performance**: Strategic indexes, caching-ready, optimized queries
- **Extensibility**: Easy to add features, ML models, microservices
