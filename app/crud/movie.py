"""CRUD operations for Movie model."""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, text
from app.models.movie import Movie
from typing import Optional, List


async def get_movie_by_id(db: AsyncSession, movie_id: int) -> Optional[Movie]:
    """Retrieve a movie by ID."""
    result = await db.execute(select(Movie).where(Movie.id == movie_id))
    return result.scalar_one_or_none()


async def get_movies(
    db: AsyncSession, 
    skip: int = 0, 
    limit: int = 100,
    genre: Optional[str] = None
) -> List[Movie]:
    """
    Retrieve a list of movies with pagination and optional genre filter.
    
    Args:
        db: Database session
        skip: Number of records to skip (for pagination)
        limit: Maximum number of records to return
        genre: Optional genre filter
    """
    query = select(Movie)
    
    if genre:
        # Use PostgreSQL array @> operator (contains)
        query = query.where(text(f":genre = ANY(movies.genres)")).params(genre=genre)
    
    query = query.offset(skip).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()


async def get_movies_count(db: AsyncSession, genre: Optional[str] = None) -> int:
    """Get total count of movies, optionally filtered by genre."""
    query = select(func.count(Movie.id))
    
    if genre:
        query = query.where(text(f":genre = ANY(movies.genres)")).params(genre=genre)
    
    result = await db.execute(query)
    return result.scalar()


async def search_movies(db: AsyncSession, title: str, limit: int = 10) -> List[Movie]:
    """Search movies by title (case-insensitive partial match)."""
    result = await db.execute(
        select(Movie)
        .where(Movie.title.ilike(f"%{title}%"))
        .limit(limit)
    )
    return result.scalars().all()
