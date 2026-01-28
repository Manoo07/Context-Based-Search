"""Pydantic schemas for Rating model."""
from pydantic import BaseModel, Field
from typing import Optional


class RatingBase(BaseModel):
    """Base rating schema with common attributes."""
    rating: int = Field(..., ge=1, le=5, description="Rating value (1-5 stars)")
    

class RatingCreate(RatingBase):
    """Schema for creating a new rating."""
    user_id: int = Field(..., description="User ID who rated")
    movie_id: int = Field(..., description="Movie ID being rated")


class Rating(RatingBase):
    """Schema for rating responses."""
    id: int = Field(..., description="Unique rating identifier")
    user_id: int = Field(..., description="User ID who rated")
    movie_id: int = Field(..., description="Movie ID being rated")
    timestamp: int = Field(..., description="Unix timestamp of when rating was created")
    
    model_config = {"from_attributes": True}


class RatingWithDetails(Rating):
    """Schema for rating with user and movie details."""
    user_age: Optional[int] = None
    user_occupation: Optional[str] = None
    movie_title: Optional[str] = None
    movie_genres: Optional[list] = None
