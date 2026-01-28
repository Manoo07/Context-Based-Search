"""
Load modern movies (2000-2024) from MovieLens Latest Small dataset.

This script adds movies from 2000 onwards to complement the MovieLens 100K dataset.
"""

import asyncio
import csv
import re
from datetime import datetime
from pathlib import Path
import sys

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import AsyncSessionLocal
from app.models.movie import Movie


def extract_year_from_title(title: str) -> tuple[str, int | None]:
    """
    Extract year from movie title.
    
    Example: "Toy Story (1995)" -> ("Toy Story", 1995)
    """
    match = re.search(r'\((\d{4})\)$', title.strip())
    if match:
        year = int(match.group(1))
        clean_title = title[:match.start()].strip()
        return clean_title, year
    return title, None


def parse_genres(genre_str: str) -> list[str]:
    """
    Parse pipe-separated genres.
    
    Example: "Action|Adventure|Sci-Fi" -> ["Action", "Adventure", "Sci-Fi"]
    """
    if not genre_str or genre_str == "(no genres listed)":
        return []
    return [g.strip() for g in genre_str.split('|')]


async def get_existing_movie_ids(db: AsyncSession) -> set[int]:
    """Get all existing movie IDs from database."""
    result = await db.execute(select(Movie.id))
    return {row[0] for row in result.fetchall()}


async def get_max_movie_id(db: AsyncSession) -> int:
    """Get the maximum movie ID in the database."""
    result = await db.execute(select(func.max(Movie.id)))
    max_id = result.scalar_one_or_none()
    return max_id if max_id else 0


async def load_modern_movies():
    """Load modern movies from MovieLens Latest Small dataset."""
    
    # Dataset path
    dataset_path = Path(__file__).parent.parent / "datasets" / "ml-latest-small" / "movies.csv"
    
    if not dataset_path.exists():
        print(f"❌ Error: Dataset not found at {dataset_path}")
        print("Please download MovieLens Latest Small dataset first.")
        return
    
    print("=" * 60)
    print("Modern Movies Loader (2000-2024)")
    print("=" * 60)
    
    async with AsyncSessionLocal() as db:
        try:
            # Get existing movie IDs to avoid duplicates
            print("\nChecking existing movies in database...")
            existing_ids = await get_existing_movie_ids(db)
            max_id = await get_max_movie_id(db)
            print(f"✓ Found {len(existing_ids)} existing movies")
            print(f"✓ Max movie ID: {max_id}")
            
            # Read and parse CSV
            print(f"\nReading movies from {dataset_path.name}...")
            
            movies_to_add = []
            skipped_old = 0
            skipped_duplicate = 0
            new_id = max_id + 1
            
            with open(dataset_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                
                for row in reader:
                    movie_id = int(row['movieId'])
                    title = row['title']
                    genres = parse_genres(row['genres'])
                    
                    # Extract year from title
                    clean_title, year = extract_year_from_title(title)
                    
                    # Skip if year is before 2000
                    if year and year < 2000:
                        skipped_old += 1
                        continue
                    
                    # Skip if already exists (by original ID or if we already added it)
                    if movie_id in existing_ids:
                        skipped_duplicate += 1
                        continue
                    
                    # Create movie object with new sequential ID
                    movie = Movie(
                        id=new_id,
                        title=title,  # Keep original format with year
                        release_date=datetime(year, 1, 1) if year else None,
                        imdb_url=None,  # Will be populated separately if needed
                        genres=genres
                    )
                    
                    movies_to_add.append(movie)
                    existing_ids.add(new_id)  # Track as added
                    new_id += 1
            
            print(f"\n✓ Parsed {len(movies_to_add)} modern movies (2000+)")
            print(f"  - Skipped {skipped_old} movies from before 2000")
            print(f"  - Skipped {skipped_duplicate} duplicate movies")
            
            if not movies_to_add:
                print("\n⚠️  No new movies to add!")
                return
            
            # Show sample of movies to be added
            print("\n📽️  Sample of movies to be added:")
            for movie in movies_to_add[:10]:
                print(f"  • {movie.title} - {', '.join(movie.genres[:3])}")
            if len(movies_to_add) > 10:
                print(f"  ... and {len(movies_to_add) - 10} more")
            
            # Confirm before insertion
            print(f"\n⚠️  About to add {len(movies_to_add)} movies to database")
            response = input("Continue? (yes/no): ").lower().strip()
            
            if response != 'yes':
                print("❌ Aborted by user")
                return
            
            # Insert in batches
            print("\nInserting movies in batches...")
            batch_size = 500
            total = len(movies_to_add)
            
            for i in range(0, total, batch_size):
                batch = movies_to_add[i:i + batch_size]
                db.add_all(batch)
                await db.commit()
                print(f"  ✓ Inserted {min(i + batch_size, total)}/{total} movies")
            
            # Verify insertion
            result = await db.execute(select(func.count(Movie.id)))
            total_count = result.scalar_one()
            
            print("\n" + "=" * 60)
            print("✅ Modern movies loaded successfully!")
            print("=" * 60)
            print(f"Total movies in database: {total_count}")
            print(f"New movies added: {len(movies_to_add)}")
            
            # Show some statistics
            print("\n📊 Statistics:")
            
            # Movies by decade
            decades = {}
            for movie in movies_to_add:
                if movie.release_date:
                    decade = (movie.release_date.year // 10) * 10
                    decades[decade] = decades.get(decade, 0) + 1
            
            print("\nMovies by decade:")
            for decade in sorted(decades.keys()):
                print(f"  {decade}s: {decades[decade]} movies")
            
            # Most common genres
            genre_count = {}
            for movie in movies_to_add:
                for genre in movie.genres:
                    genre_count[genre] = genre_count.get(genre, 0) + 1
            
            print("\nTop 10 genres:")
            for genre, count in sorted(genre_count.items(), key=lambda x: x[1], reverse=True)[:10]:
                print(f"  {genre}: {count} movies")
            
        except Exception as e:
            await db.rollback()
            print(f"\n❌ Error: {e}")
            import traceback
            traceback.print_exc()
            raise


async def main():
    """Main entry point."""
    await load_modern_movies()


if __name__ == "__main__":
    asyncio.run(main())
