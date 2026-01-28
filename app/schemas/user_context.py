"""
User context schemas for personalized recommendations.
"""
from typing import List, Optional
from pydantic import BaseModel, Field


class RecentLike(BaseModel):
    """Schema for a recently liked movie."""
    movie_id: int = Field(..., description="Movie ID")
    title: str = Field(..., description="Movie title")
    rating: int = Field(..., ge=1, le=5, description="User's rating (1-5 stars)")
    genres: List[str] = Field(default_factory=list, description="Movie genres")


class UserContext(BaseModel):
    """
    User context for personalized recommendations.
    
    This represents the user's preferences and behavior patterns
    derived from their rating history.
    """
    user_id: int = Field(..., description="User ID")
    username: str = Field(..., description="Display name (User #N)")
    
    # Demographics
    age: int = Field(..., description="User's age")
    gender: str = Field(..., description="User's gender (M/F)")
    occupation: str = Field(..., description="User's occupation")
    
    # Preferences
    top_genres: List[str] = Field(
        ..., 
        description="Top 3 favorite genres based on ratings"
    )
    
    # Recent activity
    recent_likes: List[RecentLike] = Field(
        ..., 
        description="Recently highly-rated movies (4-5 stars)"
    )
    
    # Activity metrics
    activity_level: str = Field(
        ..., 
        description="Activity level: Low, Medium, High, Very High"
    )
    total_ratings: int = Field(..., description="Total number of movies rated")
    average_rating: float = Field(..., description="User's average rating")
    
    # Statistics
    rating_distribution: dict = Field(
        ..., 
        description="Count of ratings by star value {1: X, 2: Y, ...}"
    )


class UserContextSummary(BaseModel):
    """Simplified user context for UI cards."""
    user_id: int
    username: str
    top_genres: List[str]
    recent_likes: List[str]  # Just titles
    activity_level: str
