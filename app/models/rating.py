"""
Rating model representing user-movie ratings.

Schema from u.data:
user id | item id | rating | timestamp
"""
from sqlalchemy import Column, Integer, BigInteger, ForeignKey, UniqueConstraint, Index, CheckConstraint
from app.core.database import Base


class Rating(Base):
    """
    MovieLens rating information.
    
    Fields:
    - id: Auto-incrementing primary key
    - user_id: Foreign key to users table
    - movie_id: Foreign key to movies table
    - rating: Rating value (1-5)
    - timestamp: Unix timestamp of rating
    
    Constraints:
    - Unique(user_id, movie_id): Each user can rate a movie only once
    - Check: Rating must be between 1 and 5
    """
    __tablename__ = "ratings"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    movie_id = Column(
        Integer,
        ForeignKey("movies.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    rating = Column(Integer, nullable=False)
    timestamp = Column(BigInteger, nullable=False)
    
    # Constraints and indexes
    __table_args__ = (
        # Unique constraint: one rating per user-movie pair
        UniqueConstraint('user_id', 'movie_id', name='uq_user_movie_rating'),
        
        # Check constraint: rating must be 1-5
        CheckConstraint('rating >= 1 AND rating <= 5', name='ck_rating_range'),
        
        # Composite index for recommendation queries (user's ratings)
        Index('ix_ratings_user_movie', 'user_id', 'movie_id'),
        
        # Index for movie-based queries (movie's ratings)
        Index('ix_ratings_movie_rating', 'movie_id', 'rating'),
    )
    
    def __repr__(self):
        return f"<Rating(user_id={self.user_id}, movie_id={self.movie_id}, rating={self.rating})>"
