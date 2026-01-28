"""CRUD operations for Rating model."""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.models.rating import Rating
from app.models.user import User
from app.models.movie import Movie
from typing import Optional, List


async def get_rating_by_id(db: AsyncSession, rating_id: int) -> Optional[Rating]:
    """Retrieve a rating by ID."""
    result = await db.execute(select(Rating).where(Rating.id == rating_id))
    return result.scalar_one_or_none()


async def get_user_ratings(
    db: AsyncSession, 
    user_id: int, 
    skip: int = 0, 
    limit: int = 100
) -> List[Rating]:
    """Retrieve all ratings by a specific user."""
    result = await db.execute(
        select(Rating)
        .where(Rating.user_id == user_id)
        .offset(skip)
        .limit(limit)
    )
    return result.scalars().all()


async def get_movie_ratings(
    db: AsyncSession, 
    movie_id: int, 
    skip: int = 0, 
    limit: int = 100
) -> List[Rating]:
    """Retrieve all ratings for a specific movie."""
    result = await db.execute(
        select(Rating)
        .where(Rating.movie_id == movie_id)
        .offset(skip)
        .limit(limit)
    )
    return result.scalars().all()


async def get_movie_rating_stats(db: AsyncSession, movie_id: int) -> dict:
    """Get rating statistics for a movie."""
    result = await db.execute(
        select(
            func.count(Rating.id).label('count'),
            func.avg(Rating.rating).label('average'),
            func.min(Rating.rating).label('min'),
            func.max(Rating.rating).label('max')
        )
        .where(Rating.movie_id == movie_id)
    )
    stats = result.one()
    return {
        "count": stats.count,
        "average": float(stats.average) if stats.average else 0,
        "min": stats.min,
        "max": stats.max
    }
