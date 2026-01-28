"""
MovieLens 100K Data Loader Script

This script loads the MovieLens 100K dataset into PostgreSQL database.
It handles:
- Reading MovieLens format files (pipe-delimited, tab-delimited)
- Parsing genres from binary columns
- Batch inserts for performance
- Foreign key dependencies (users → movies → ratings)
- Idempotent operations (safe to re-run)

Usage:
    python scripts/load_movielens.py

Dataset files required:
    - ml-100k/u.user (943 users)
    - ml-100k/u.item (1682 movies)
    - ml-100k/u.data (100,000 ratings)
    - ml-100k/u.genre (19 genres)
"""
import os
import sys
from pathlib import Path
from datetime import datetime
from typing import List, Dict
import logging

# Add parent directory to path to import app modules
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.dialects.postgresql import insert
from app.models import User, Movie, Rating
from app.core.config import get_settings

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Get settings
settings = get_settings()

# Create synchronous engine for data loading
# Convert async URL to sync (psycopg)
sync_db_url = settings.DATABASE_URL.replace("postgresql+asyncpg://", "postgresql+psycopg://")
engine = create_engine(sync_db_url, echo=False)
SessionLocal = sessionmaker(bind=engine)

# Define paths
BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / "ml-100k"

# Genre mapping (from u.genre)
GENRES = [
    "unknown", "Action", "Adventure", "Animation", "Children's",
    "Comedy", "Crime", "Documentary", "Drama", "Fantasy",
    "Film-Noir", "Horror", "Musical", "Mystery", "Romance",
    "Sci-Fi", "Thriller", "War", "Western"
]


def parse_date(date_str: str) -> datetime.date:
    """
    Parse MovieLens date format (DD-Mon-YYYY).
    Returns None if date is invalid or empty.
    """
    if not date_str or date_str.strip() == "":
        return None
    
    try:
        return datetime.strptime(date_str, "%d-%b-%Y").date()
    except ValueError:
        logger.warning(f"Could not parse date: {date_str}")
        return None


def parse_genres(genre_bits: List[str]) -> List[str]:
    """
    Convert binary genre columns to list of genre names.
    
    Args:
        genre_bits: List of 19 binary values (0 or 1)
    
    Returns:
        List of genre names where bit is 1
    """
    genres = []
    for i, bit in enumerate(genre_bits):
        if bit == "1":
            genres.append(GENRES[i])
    return genres if genres else ["unknown"]


def load_users(session) -> int:
    """
    Load users from u.user file.
    
    Format: user_id|age|gender|occupation|zip_code
    """
    logger.info("Loading users...")
    user_file = DATA_DIR / "u.user"
    
    if not user_file.exists():
        logger.error(f"User file not found: {user_file}")
        return 0
    
    users = []
    with open(user_file, 'r', encoding='latin-1') as f:
        for line in f:
            parts = line.strip().split('|')
            if len(parts) == 5:
                users.append({
                    'id': int(parts[0]),
                    'age': int(parts[1]),
                    'gender': parts[2],
                    'occupation': parts[3],
                    'zip_code': parts[4]
                })
    
    # Batch insert with conflict handling (idempotent)
    if users:
        stmt = insert(User).values(users)
        stmt = stmt.on_conflict_do_nothing(index_elements=['id'])
        session.execute(stmt)
        session.commit()
        logger.info(f"✓ Loaded {len(users)} users")
    
    return len(users)


def load_movies(session) -> int:
    """
    Load movies from u.item file.
    
    Format: movie_id|title|release_date|video_release_date|IMDb_URL|genre_bits...
    The last 19 columns are binary indicators for each genre.
    """
    logger.info("Loading movies...")
    movie_file = DATA_DIR / "u.item"
    
    if not movie_file.exists():
        logger.error(f"Movie file not found: {movie_file}")
        return 0
    
    movies = []
    with open(movie_file, 'r', encoding='latin-1') as f:
        for line in f:
            parts = line.strip().split('|')
            if len(parts) >= 24:  # 5 info columns + 19 genre columns
                movie_id = int(parts[0])
                title = parts[1]
                release_date = parse_date(parts[2])
                imdb_url = parts[4] if parts[4] else None
                genre_bits = parts[5:24]  # Last 19 columns
                genres = parse_genres(genre_bits)
                
                movies.append({
                    'id': movie_id,
                    'title': title,
                    'release_date': release_date,
                    'imdb_url': imdb_url,
                    'genres': genres
                })
    
    # Batch insert with conflict handling
    if movies:
        # Insert in batches of 500 for better performance
        batch_size = 500
        for i in range(0, len(movies), batch_size):
            batch = movies[i:i + batch_size]
            stmt = insert(Movie).values(batch)
            stmt = stmt.on_conflict_do_nothing(index_elements=['id'])
            session.execute(stmt)
        
        session.commit()
        logger.info(f"✓ Loaded {len(movies)} movies")
    
    return len(movies)


def load_ratings(session) -> int:
    """
    Load ratings from u.data file.
    
    Format: user_id<tab>movie_id<tab>rating<tab>timestamp
    """
    logger.info("Loading ratings...")
    rating_file = DATA_DIR / "u.data"
    
    if not rating_file.exists():
        logger.error(f"Rating file not found: {rating_file}")
        return 0
    
    ratings = []
    with open(rating_file, 'r', encoding='latin-1') as f:
        for line in f:
            parts = line.strip().split('\t')
            if len(parts) == 4:
                ratings.append({
                    'user_id': int(parts[0]),
                    'movie_id': int(parts[1]),
                    'rating': int(parts[2]),
                    'timestamp': int(parts[3])
                })
    
    # Batch insert with conflict handling
    if ratings:
        logger.info(f"Inserting {len(ratings)} ratings in batches...")
        batch_size = 5000
        for i in range(0, len(ratings), batch_size):
            batch = ratings[i:i + batch_size]
            stmt = insert(Rating).values(batch)
            # Use unique constraint on (user_id, movie_id) to avoid duplicates
            stmt = stmt.on_conflict_do_nothing(
                index_elements=['user_id', 'movie_id']
            )
            session.execute(stmt)
            
            if (i + batch_size) % 20000 == 0:
                logger.info(f"  Progress: {min(i + batch_size, len(ratings))}/{len(ratings)} ratings")
        
        session.commit()
        logger.info(f"✓ Loaded {len(ratings)} ratings")
    
    return len(ratings)


def verify_data(session):
    """Verify loaded data counts."""
    logger.info("\n" + "="*50)
    logger.info("Data Verification")
    logger.info("="*50)
    
    user_count = session.query(User).count()
    movie_count = session.query(Movie).count()
    rating_count = session.query(Rating).count()
    
    logger.info(f"Users in database:   {user_count}")
    logger.info(f"Movies in database:  {movie_count}")
    logger.info(f"Ratings in database: {rating_count}")
    
    # Show sample user
    sample_user = session.query(User).first()
    if sample_user:
        logger.info(f"\nSample User: {sample_user}")
    
    # Show sample movie
    sample_movie = session.query(Movie).first()
    if sample_movie:
        logger.info(f"Sample Movie: {sample_movie}")
        logger.info(f"  Genres: {sample_movie.genres}")
    
    logger.info("="*50 + "\n")


def main():
    """Main execution function."""
    logger.info("="*50)
    logger.info("MovieLens 100K Data Loader")
    logger.info("="*50)
    
    # Check if data directory exists
    if not DATA_DIR.exists():
        logger.error(f"Data directory not found: {DATA_DIR}")
        logger.error("Please ensure ml-100k directory exists with MovieLens data files.")
        sys.exit(1)
    
    # Create database session
    session = SessionLocal()
    
    try:
        # Load data in order (respecting FK constraints)
        load_users(session)
        load_movies(session)
        load_ratings(session)
        
        # Verify loaded data
        verify_data(session)
        
        logger.info("✓ Data loading completed successfully!")
        
    except Exception as e:
        logger.error(f"Error loading data: {e}")
        session.rollback()
        raise
    finally:
        session.close()


if __name__ == "__main__":
    main()
