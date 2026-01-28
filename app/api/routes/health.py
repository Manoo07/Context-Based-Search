"""Health check and user routes with comprehensive Swagger documentation."""
from fastapi import APIRouter, Depends, HTTPException, Query, Path
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
from app.core.database import get_db
from app.core.cache import user_context_cache
from app.crud import user as user_crud
from app.schemas.user import User
from app.schemas.user_context import UserContext
from app.services.user_context import UserContextService

router = APIRouter()


@router.get(
    "/health",
    summary="Health check",
    description="""
    Simple health check endpoint to verify the API is running.
    
    **Returns:**
    - Service status
    - API name
    - Version number
    
    **Use Case:**
    - Monitoring and load balancer health checks
    - Verify API deployment
    - Check service availability
    """,
    responses={
        200: {
            "description": "Service is healthy and operational",
            "content": {
                "application/json": {
                    "example": {
                        "status": "healthy",
                        "service": "MovieRec API",
                        "version": "1.0.0"
                    }
                }
            }
        }
    },
    tags=["system"]
)
async def health_check():
    """Health check endpoint - confirms API is running."""
    return {
        "status": "healthy",
        "service": "MovieRec API",
        "version": "1.0.0"
    }


@router.get(
    "/users/{user_id}",
    response_model=User,
    summary="Get user by ID",
    description="""
    Retrieve demographic information about a specific user from the MovieLens 100K dataset.
    
    **User Demographics:**
    - Age
    - Gender (M/F)
    - Occupation
    - Zip code
    
    **Dataset Info:**
    - Total users: 943
    - Valid user IDs: 1-943
    - All users have rated at least 20 movies
    """,
    responses={
        200: {
            "description": "User found successfully",
            "content": {
                "application/json": {
                    "example": {
                        "id": 1,
                        "age": 24,
                        "gender": "M",
                        "occupation": "technician",
                        "zip_code": "85711"
                    }
                }
            }
        },
        404: {
            "description": "User not found",
            "content": {
                "application/json": {
                    "example": {"detail": "User 999 not found"}
                }
            }
        }
    },
    tags=["users"]
)
async def get_user(
    user_id: int = Path(
        ...,
        ge=1,
        le=943,
        description="User ID from MovieLens dataset (1-943)",
        example=1
    ),
    db: AsyncSession = Depends(get_db)
):
    """Get a specific user by their ID."""
    user = await user_crud.get_user_by_id(db, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail=f"User {user_id} not found")
    return user


@router.get(
    "/users",
    response_model=List[User],
    summary="List all users",
    description="""
    Retrieve a paginated list of users from the MovieLens 100K dataset.
    
    **Features:**
    - Pagination with skip and limit
    - Returns user demographics
    
    **Dataset Info:**
    - 943 total users
    - Age range: 7-73 years
    - 21 different occupations
    """,
    responses={
        200: {
            "description": "List of users",
            "content": {
                "application/json": {
                    "example": [
                        {
                            "id": 1,
                            "age": 24,
                            "gender": "M",
                            "occupation": "technician",
                            "zip_code": "85711"
                        }
                    ]
                }
            }
        }
    },
    tags=["users"]
)
async def list_users(
    skip: int = Query(0, ge=0, description="Number of users to skip"),
    limit: int = Query(10, ge=1, le=100, description="Maximum number of users to return"),
    db: AsyncSession = Depends(get_db)
):
    """List users with pagination."""
    users = await user_crud.get_users(db, skip=skip, limit=limit)
    return users


@router.get(
    "/users/{user_id}/context",
    response_model=UserContext,
    summary="Get user context",
    description="""
    **Get personalized user context based on rating history.**
    
    This endpoint analyzes the user's rating history to build a comprehensive
    profile that can be used for:
    - Personalized recommendations
    - UI display (user cards)
    - Understanding user preferences
    
    ### What's Included
    
    **Demographics:**
    - Age, gender, occupation
    
    **Preferences:**
    - Top 3 favorite genres (weighted by ratings)
    - Recent likes (movies rated 4-5 stars)
    
    **Activity Metrics:**
    - Total ratings count
    - Average rating
    - Activity level (Low, Medium, High, Very High)
    - Rating distribution (1-5 stars)
    
    ### How It Works
    
    1. **Genre Preferences:** Analyzes all rated movies, weights genres by rating
       - 5 stars = +2 points
       - 4 stars = +1 point
       - 3 stars = 0 points
       - 2 stars = -1 point
       - 1 star = -2 points
    
    2. **Recent Likes:** Shows most recently rated movies with 4-5 stars
    
    3. **Activity Level:** Based on total ratings
       - Low: < 20 ratings
       - Medium: 20-49 ratings
       - High: 50-99 ratings
       - Very High: 100+ ratings
    
    ### Use Cases
    
    - Display user profile cards in UI
    - Personalize search results
    - Recommend movies matching top genres
    - Show "Because you liked..." suggestions
    """,
    responses={
        200: {
            "description": "User context retrieved successfully",
            "content": {
                "application/json": {
                    "example": {
                        "user_id": 42,
                        "username": "User #42",
                        "age": 24,
                        "gender": "M",
                        "occupation": "technician",
                        "top_genres": ["Action", "Sci-Fi", "Thriller"],
                        "recent_likes": [
                            {
                                "movie_id": 50,
                                "title": "Star Wars (1977)",
                                "rating": 5,
                                "genres": ["Action", "Adventure", "Sci-Fi"]
                            },
                            {
                                "movie_id": 172,
                                "title": "Terminator 2: Judgment Day (1991)",
                                "rating": 5,
                                "genres": ["Action", "Sci-Fi", "Thriller"]
                            },
                            {
                                "movie_id": 98,
                                "title": "Blade Runner (1982)",
                                "rating": 4,
                                "genres": ["Film-Noir", "Sci-Fi", "Thriller"]
                            }
                        ],
                        "activity_level": "High",
                        "total_ratings": 72,
                        "average_rating": 3.85,
                        "rating_distribution": {
                            "1": 2,
                            "2": 5,
                            "3": 18,
                            "4": 32,
                            "5": 15
                        }
                    }
                }
            }
        },
        404: {
            "description": "User not found",
            "content": {
                "application/json": {
                    "example": {"detail": "User 999 not found"}
                }
            }
        }
    },
    tags=["users"]
)
async def get_user_context(
    user_id: int = Path(..., ge=1, le=943, description="User ID (1-943)"),
    db: AsyncSession = Depends(get_db)
):
    """Get comprehensive user context from rating history."""
    # Check cache first
    cached_context = user_context_cache.get(user_id)
    if cached_context:
        return cached_context
    
    # Compute context from database
    context = await UserContextService.get_user_context(db, user_id)
    
    if not context:
        raise HTTPException(status_code=404, detail=f"User {user_id} not found")
    
    # Cache the result
    user_context_cache.set(user_id, context)
    
    return context

