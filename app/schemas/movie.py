"""Pydantic schemas for Movie model."""
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import date


class MovieBase(BaseModel):
    """Base movie schema with common attributes."""
    title: str = Field(..., max_length=255, description="Movie title (includes year)")
    release_date: Optional[date] = Field(None, description="Movie release date")
    imdb_url: Optional[str] = Field(None, description="IMDb URL")
    genres: List[str] = Field(default_factory=list, description="List of movie genres")


class MovieCreate(MovieBase):
    """Schema for creating a new movie."""
    pass


class Movie(MovieBase):
    """Schema for movie responses."""
    id: int = Field(..., description="Unique movie identifier")
    
    model_config = {"from_attributes": True}


class MovieList(BaseModel):
    """Schema for paginated movie list response."""
    movies: List[Movie]
    total: int
    skip: int
    limit: int
