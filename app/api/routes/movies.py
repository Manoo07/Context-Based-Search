"""Movie endpoints with comprehensive Swagger documentation."""
from fastapi import APIRouter, Depends, HTTPException, Query, Path
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional, List
from app.core.database import get_db
from app.crud import movie as movie_crud
from app.schemas.movie import Movie, MovieList

router = APIRouter()


@router.get(
    "/movies",
    response_model=MovieList,
    summary="List all movies",
    description="""
    Retrieve a paginated list of movies from the MovieLens 100K dataset.
    
    **Features:**
    - Pagination support with skip and limit parameters
    - Optional filtering by genre
    - Returns total count for pagination UI
    
    **Dataset Info:**
    - Total movies: 1,682
    - 19 possible genres
    - Movies from 1920s to 1990s
    """,
    responses={
        200: {
            "description": "Successful response with list of movies",
            "content": {
                "application/json": {
                    "example": {
                        "movies": [
                            {
                                "id": 1,
                                "title": "Toy Story (1995)",
                                "release_date": "1995-01-01",
                                "imdb_url": "http://us.imdb.com/M/title-exact?Toy%20Story%20(1995)",
                                "genres": ["Animation", "Children's", "Comedy"]
                            }
                        ],
                        "total": 1682,
                        "skip": 0,
                        "limit": 10
                    }
                }
            }
        }
    },
    tags=["movies"]
)
async def list_movies(
    skip: int = Query(
        0, 
        ge=0, 
        description="Number of movies to skip (for pagination)",
        example=0
    ),
    limit: int = Query(
        10, 
        ge=1, 
        le=100, 
        description="Maximum number of movies to return (max 100)",
        example=10
    ),
    genre: Optional[str] = Query(
        None,
        description="Filter by genre (e.g., 'Action', 'Comedy', 'Drama')",
        example="Action"
    ),
    db: AsyncSession = Depends(get_db)
):
    """List movies with optional genre filter and pagination."""
    movies = await movie_crud.get_movies(db, skip=skip, limit=limit, genre=genre)
    total = await movie_crud.get_movies_count(db, genre=genre)
    
    return {
        "movies": movies,
        "total": total,
        "skip": skip,
        "limit": limit
    }


@router.get(
    "/movies/{movie_id}",
    response_model=Movie,
    summary="Get movie by ID",
    description="""
    Retrieve detailed information about a specific movie.
    
    **Returns:**
    - Movie metadata (title, release date, IMDb URL)
    - List of genres as an array
    
    **Movie IDs:**
    - Valid range: 1 to 1682
    - Some IDs may not exist in the dataset
    """,
    responses={
        200: {
            "description": "Movie found and returned successfully",
            "content": {
                "application/json": {
                    "example": {
                        "id": 1,
                        "title": "Toy Story (1995)",
                        "release_date": "1995-01-01",
                        "imdb_url": "http://us.imdb.com/M/title-exact?Toy%20Story%20(1995)",
                        "genres": ["Animation", "Children's", "Comedy"]
                    }
                }
            }
        },
        404: {
            "description": "Movie not found",
            "content": {
                "application/json": {
                    "example": {"detail": "Movie 9999 not found"}
                }
            }
        }
    },
    tags=["movies"]
)
async def get_movie(
    movie_id: int = Path(
        ...,
        ge=1,
        description="The ID of the movie to retrieve",
        example=1
    ),
    db: AsyncSession = Depends(get_db)
):
    """Get a specific movie by its ID."""
    movie = await movie_crud.get_movie_by_id(db, movie_id)
    if movie is None:
        raise HTTPException(status_code=404, detail=f"Movie {movie_id} not found")
    return movie


@router.get(
    "/movies/search/{title}",
    response_model=List[Movie],
    summary="Search movies by title",
    description="""
    Search for movies by title using case-insensitive partial matching.
    
    **Examples:**
    - "toy" → finds "Toy Story (1995)"
    - "star wars" → finds all Star Wars movies
    - "the" → finds all movies with "the" in title
    
    **Note:** Returns up to 10 results by default.
    """,
    responses={
        200: {
            "description": "List of matching movies",
            "content": {
                "application/json": {
                    "example": [
                        {
                            "id": 1,
                            "title": "Toy Story (1995)",
                            "release_date": "1995-01-01",
                            "imdb_url": "http://us.imdb.com/M/title-exact?Toy%20Story%20(1995)",
                            "genres": ["Animation", "Children's", "Comedy"]
                        }
                    ]
                }
            }
        }
    },
    tags=["movies"]
)
async def search_movies(
    title: str = Path(
        ...,
        min_length=1,
        description="Title or partial title to search for",
        example="toy"
    ),
    limit: int = Query(
        10,
        ge=1,
        le=50,
        description="Maximum number of results to return",
        example=10
    ),
    db: AsyncSession = Depends(get_db)
):
    """Search for movies by title (case-insensitive partial match)."""
    movies = await movie_crud.search_movies(db, title, limit)
    return movies


@router.get(
    "/genres",
    response_model=List[str],
    summary="List all available genres",
    description="""
    Get a list of all genres available in the MovieLens 100K dataset.
    
    **Available Genres:**
    - Action, Adventure, Animation, Children's, Comedy
    - Crime, Documentary, Drama, Fantasy, Film-Noir
    - Horror, Musical, Mystery, Romance, Sci-Fi
    - Thriller, War, Western, unknown
    """,
    responses={
        200: {
            "description": "List of all available genres",
            "content": {
                "application/json": {
                    "example": [
                        "Action", "Adventure", "Animation", "Children's", 
                        "Comedy", "Crime", "Documentary", "Drama"
                    ]
                }
            }
        }
    },
    tags=["movies"]
)
async def list_genres():
    """List all available movie genres."""
    genres = [
        "unknown", "Action", "Adventure", "Animation", "Children's",
        "Comedy", "Crime", "Documentary", "Drama", "Fantasy",
        "Film-Noir", "Horror", "Musical", "Mystery", "Romance",
        "Sci-Fi", "Thriller", "War", "Western"
    ]
    return genres
