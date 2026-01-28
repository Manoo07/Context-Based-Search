"""
Models package initialization.
Import all models here for Alembic to detect them.
"""
from app.models.user import User
from app.models.movie import Movie
from app.models.rating import Rating

__all__ = ["User", "Movie", "Rating"]
