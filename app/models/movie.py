"""
Movie model representing MovieLens movies.

Schema from u.item:
movie id | movie title | release date | video release date | IMDb URL | genres (19 binary columns)

Design Decision: Genres Storage
- Option 1: PostgreSQL ARRAY type → simpler queries, denormalized
- Option 2: Separate genres table with many-to-many relationship → normalized, complex queries
- **Choice: PostgreSQL ARRAY** because:
  * MovieLens has fixed genre set (19 genres)
  * Recommendation systems often need all genres at once (no joins)
  * Easier to serialize for ML pipelines
  * Modern PostgreSQL has good array support with GIN indexes
"""
from sqlalchemy import Column, Integer, String, Date, Text, ARRAY, Index
from app.core.database import Base


class Movie(Base):
    """
    MovieLens movie information.
    
    Fields:
    - id: Movie ID (1-1682 in MovieLens 100K)
    - title: Movie title (includes year in parentheses)
    - release_date: Release date (can be null)
    - imdb_url: IMDb URL
    - genres: Array of genre strings (e.g., ['Action', 'Adventure'])
    """
    __tablename__ = "movies"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    release_date = Column(Date, nullable=True)
    imdb_url = Column(Text, nullable=True)
    genres = Column(ARRAY(String), nullable=False, default=list)
    
    # Indexes for search and filtering
    __table_args__ = (
        Index('ix_movies_title', 'title'),
        # GIN index for efficient array searches (e.g., WHERE 'Action' = ANY(genres))
        Index('ix_movies_genres', 'genres', postgresql_using='gin'),
    )
    
    def __repr__(self):
        return f"<Movie(id={self.id}, title={self.title})>"
