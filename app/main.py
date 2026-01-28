"""
FastAPI application entry point with comprehensive API documentation.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi
from app.core.config import get_settings
from app.api.routes import health, movies, ratings, search

settings = get_settings()

# Create FastAPI application with enhanced metadata
app = FastAPI(
    title=settings.PROJECT_NAME,
    debug=settings.DEBUG,
    version="1.0.0",
    description="""
## MovieRec API - Movie Recommendation System Backend

A production-ready REST API for movie recommendations using the **MovieLens 100K dataset**.

### Dataset Information
- **943 users** with demographic information (age, gender, occupation)
- **1,682 movies** with genres and IMDb links
- **100,000 ratings** (1-5 stars) spanning multiple years

### Features
- 🎬 Movie catalog with genre filtering
- 👤 User demographic data
- ⭐ Rating analysis and statistics
- 🔍 **Elasticsearch-powered search** (NEW!)
- 📊 Aggregated statistics

### Tech Stack
- **Framework:** FastAPI (async Python)
- **Database:** PostgreSQL 16
- **Search:** Elasticsearch 8.11 (text retrieval)
- **ORM:** SQLAlchemy 2.0 (async)
- **Migrations:** Alembic

### Use Cases
- Build recommendation algorithms
- Analyze user behavior patterns
- Study movie rating distributions
- Create personalized movie suggestions
- Train machine learning models

### Resources
- [MovieLens Dataset](https://grouplens.org/datasets/movielens/)
- [GitHub Repository](#)
- [API Documentation](http://localhost:8000/docs)
    """,
    contact={
        "name": "MovieRec API Support",
        "email": "support@movierec.example.com",
    },
    license_info={
        "name": "MIT License",
        "url": "https://opensource.org/licenses/MIT",
    },
    openapi_tags=[
        {
            "name": "system",
            "description": "System health and status endpoints"
        },
        {
            "name": "users",
            "description": "Operations with users - retrieve user demographics and information"
        },
        {
            "name": "movies",
            "description": "Movie catalog operations - browse, search, and filter movies"
        },
        {
            "name": "ratings",
            "description": "Rating operations - view user ratings and movie statistics"
        },
        {
            "name": "search",
            "description": "Movie search powered by Elasticsearch - fast text-based retrieval"
        }
    ]
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins
    allow_credentials=True,
    allow_methods=["*"],  # Allow all methods
    allow_headers=["*"],  # Allow all headers
)

# Include routers
app.include_router(health.router, prefix=settings.API_V1_PREFIX, tags=["system", "users"])
app.include_router(movies.router, prefix=settings.API_V1_PREFIX, tags=["movies"])
app.include_router(ratings.router, prefix=settings.API_V1_PREFIX, tags=["ratings"])
app.include_router(search.router, prefix=settings.API_V1_PREFIX, tags=["search"])


@app.get(
    "/",
    tags=["system"],
    summary="API Root",
    description="Welcome endpoint with API information and navigation links"
)
async def root():
    """
    Root endpoint providing API navigation and information.
    
    Returns links to:
    - Interactive API documentation (Swagger UI)
    - Alternative documentation (ReDoc)
    - Health check endpoint
    """
    return {
        "message": "Welcome to MovieRec API",
        "version": "1.0.0",
        "description": "Movie Recommendation System with MovieLens 100K dataset",
        "documentation": {
            "swagger_ui": f"{settings.API_V1_PREFIX.rstrip('/')}/../../docs",
            "redoc": f"{settings.API_V1_PREFIX.rstrip('/')}/../../redoc",
            "openapi_json": "/openapi.json"
        },
        "endpoints": {
            "health": f"{settings.API_V1_PREFIX}/health",
            "search": f"{settings.API_V1_PREFIX}/search",
            "users": f"{settings.API_V1_PREFIX}/users",
            "movies": f"{settings.API_V1_PREFIX}/movies",
            "ratings": f"{settings.API_V1_PREFIX}/users/{{user_id}}/ratings"
        },
        "dataset": {
            "users": 943,
            "movies": 1682,
            "ratings": 100000
        }
    }


def custom_openapi():
    """
    Customize OpenAPI schema with additional information.
    """
    if app.openapi_schema:
        return app.openapi_schema
    
    openapi_schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
    )
    
    # Add custom schema properties
    openapi_schema["info"]["x-logo"] = {
        "url": "https://fastapi.tiangolo.com/img/logo-margin/logo-teal.png"
    }
    
    app.openapi_schema = openapi_schema
    return app.openapi_schema


app.openapi = custom_openapi
