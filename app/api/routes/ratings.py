"""Rating endpoints with comprehensive Swagger documentation."""
from fastapi import APIRouter, Depends, HTTPException, Query, Path
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
from app.core.database import get_db
from app.crud import rating as rating_crud
from app.schemas.rating import Rating

router = APIRouter()


@router.get(
    "/users/{user_id}/ratings",
    response_model=List[Rating],
    summary="Get user's ratings",
    description="""
    Retrieve all ratings submitted by a specific user.
    
    **Use Cases:**
    - View user's rating history
    - Analyze user preferences
    - Build user profiles for recommendations
    
    **Dataset Info:**
    - Users can rate movies on a scale of 1-5 stars
    - Each user has rated multiple movies
    - Timestamps indicate when ratings were made
    """,
    responses={
        200: {
            "description": "List of user's ratings",
            "content": {
                "application/json": {
                    "example": [
                        {
                            "id": 1,
                            "user_id": 1,
                            "movie_id": 242,
                            "rating": 3,
                            "timestamp": 881250949
                        }
                    ]
                }
            }
        }
    },
    tags=["ratings"]
)
async def get_user_ratings(
    user_id: int = Path(
        ...,
        ge=1,
        description="User ID (1-943)",
        example=1
    ),
    skip: int = Query(0, ge=0, description="Number of ratings to skip"),
    limit: int = Query(10, ge=1, le=100, description="Max ratings to return"),
    db: AsyncSession = Depends(get_db)
):
    """Get all ratings by a specific user."""
    ratings = await rating_crud.get_user_ratings(db, user_id, skip, limit)
    return ratings


@router.get(
    "/movies/{movie_id}/ratings",
    response_model=List[Rating],
    summary="Get movie's ratings",
    description="""
    Retrieve all ratings for a specific movie.
    
    **Use Cases:**
    - View movie's rating distribution
    - Analyze movie popularity
    - Calculate average ratings
    
    **Features:**
    - Paginated results
    - Includes user IDs and timestamps
    - Can be used with statistics endpoint for aggregated data
    """,
    responses={
        200: {
            "description": "List of movie's ratings",
            "content": {
                "application/json": {
                    "example": [
                        {
                            "id": 1,
                            "user_id": 196,
                            "movie_id": 242,
                            "rating": 3,
                            "timestamp": 881250949
                        }
                    ]
                }
            }
        }
    },
    tags=["ratings"]
)
async def get_movie_ratings(
    movie_id: int = Path(
        ...,
        ge=1,
        description="Movie ID (1-1682)",
        example=1
    ),
    skip: int = Query(0, ge=0, description="Number of ratings to skip"),
    limit: int = Query(10, ge=1, le=100, description="Max ratings to return"),
    db: AsyncSession = Depends(get_db)
):
    """Get all ratings for a specific movie."""
    ratings = await rating_crud.get_movie_ratings(db, movie_id, skip, limit)
    return ratings


@router.get(
    "/movies/{movie_id}/statistics",
    summary="Get movie rating statistics",
    description="""
    Get aggregated rating statistics for a movie.
    
    **Returns:**
    - Total number of ratings
    - Average rating
    - Minimum rating
    - Maximum rating
    
    **Example Use Cases:**
    - Display average rating on movie cards
    - Sort movies by popularity (rating count)
    - Filter highly-rated movies (avg >= 4.0)
    """,
    responses={
        200: {
            "description": "Movie rating statistics",
            "content": {
                "application/json": {
                    "example": {
                        "count": 583,
                        "average": 4.15,
                        "min": 1,
                        "max": 5
                    }
                }
            }
        }
    },
    tags=["ratings"]
)
async def get_movie_statistics(
    movie_id: int = Path(
        ...,
        ge=1,
        description="Movie ID (1-1682)",
        example=1
    ),
    db: AsyncSession = Depends(get_db)
):
    """Get rating statistics for a specific movie."""
    stats = await rating_crud.get_movie_rating_stats(db, movie_id)
    return stats
