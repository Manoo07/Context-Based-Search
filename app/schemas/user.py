"""Pydantic schemas for User model."""
from pydantic import BaseModel, Field


class UserBase(BaseModel):
    """Base user schema with common attributes."""
    age: int = Field(..., ge=1, le=120, description="User's age")
    gender: str = Field(..., pattern="^[MF]$", description="User's gender (M or F)")
    occupation: str = Field(..., max_length=50, description="User's occupation")
    zip_code: str = Field(..., max_length=10, description="User's zip code")


class UserCreate(UserBase):
    """Schema for creating a new user."""
    pass


class User(UserBase):
    """Schema for user responses."""
    id: int
    
    model_config = {"from_attributes": True}
