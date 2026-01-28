"""
Script to index movies from PostgreSQL into Elasticsearch.
This creates the search index for movie retrieval.
"""
import asyncio
import sys
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))

from sqlalchemy import select, func, text
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import AsyncSessionLocal
from app.core.elasticsearch import get_es_client, close_es_client
from app.core.config import get_settings
from app.models.movie import Movie
from app.models.rating import Rating
from app.search.mappings import MOVIE_INDEX_MAPPING

settings = get_settings()


async def create_index():
    """Create Elasticsearch index with proper mapping."""
    es = await get_es_client()
    
    # Delete index if it exists
    try:
        exists = await es.indices.exists(index=settings.ELASTICSEARCH_INDEX)
        if exists:
            print(f"Deleting existing index: {settings.ELASTICSEARCH_INDEX}")
            await es.indices.delete(index=settings.ELASTICSEARCH_INDEX)
    except Exception as e:
        print(f"Note: Could not check/delete index: {e}")
    
    # Create new index
    print(f"Creating index: {settings.ELASTICSEARCH_INDEX}")
    await es.indices.create(
        index=settings.ELASTICSEARCH_INDEX,
        mappings=MOVIE_INDEX_MAPPING["mappings"],
        settings=MOVIE_INDEX_MAPPING["settings"]
    )
    print("✓ Index created successfully")


async def get_movie_statistics(session: AsyncSession):
    """Get rating statistics for all movies."""
    query = select(
        Rating.movie_id,
        func.count(Rating.id).label('rating_count'),
        func.avg(Rating.rating).label('average_rating')
    ).group_by(Rating.movie_id)
    
    result = await session.execute(query)
    stats = {row.movie_id: {
        'rating_count': row.rating_count,
        'average_rating': float(row.average_rating) if row.average_rating else 0.0
    } for row in result}
    
    return stats


async def index_movies():
    """Index all movies from PostgreSQL to Elasticsearch."""
    es = await get_es_client()
    
    async with AsyncSessionLocal() as session:
        # Get rating statistics
        print("Fetching movie statistics...")
        stats = await get_movie_statistics(session)
        print(f"✓ Statistics fetched for {len(stats)} movies")
        
        # Fetch all movies
        print("Fetching movies from database...")
        result = await session.execute(select(Movie))
        movies = result.scalars().all()
        print(f"✓ Found {len(movies)} movies")
        
        # Prepare bulk indexing
        print("Indexing movies to Elasticsearch...")
        bulk_data = []
        
        for movie in movies:
            # Extract release year from title or release_date
            release_year = None
            if movie.release_date:
                release_year = movie.release_date.year
            elif movie.title:
                # Try to extract year from title (e.g., "Toy Story (1995)")
                import re
                match = re.search(r'\((\d{4})\)', movie.title)
                if match:
                    release_year = int(match.group(1))
            
            # Get statistics for this movie
            movie_stats = stats.get(movie.id, {'rating_count': 0, 'average_rating': 0.0})
            
            # Calculate popularity score (normalized rating count)
            popularity = movie_stats['rating_count'] / 100.0  # Simple normalization
            
            # Prepare document
            doc = {
                "movie_id": movie.id,
                "title": movie.title,
                "genres": movie.genres or [],
                "release_year": release_year,
                "release_date": movie.release_date.isoformat() if movie.release_date else None,
                "imdb_url": movie.imdb_url,
                "popularity": popularity,
                "rating_count": movie_stats['rating_count'],
                "average_rating": movie_stats['average_rating']
            }
            
            # Add to bulk data
            bulk_data.append({"index": {"_index": settings.ELASTICSEARCH_INDEX, "_id": movie.id}})
            bulk_data.append(doc)
        
        # Bulk index
        if bulk_data:
            from elasticsearch.helpers import async_bulk
            
            # Convert to proper format for async_bulk
            actions = []
            for i in range(0, len(bulk_data), 2):
                action = bulk_data[i+1]
                action['_index'] = settings.ELASTICSEARCH_INDEX
                action['_id'] = action['movie_id']
                actions.append(action)
            
            success, failed = await async_bulk(es, actions, raise_on_error=False)
            print(f"✓ Indexed {success} movies successfully")
            if failed:
                print(f"✗ Failed to index {len(failed)} movies")
        
        # Refresh index
        await es.indices.refresh(index=settings.ELASTICSEARCH_INDEX)
        print("✓ Index refreshed")


async def verify_index():
    """Verify the index was created successfully."""
    es = await get_es_client()
    
    # Check index exists
    exists = await es.indices.exists(index=settings.ELASTICSEARCH_INDEX)
    print(f"\nIndex exists: {exists}")
    
    # Get document count
    count = await es.count(index=settings.ELASTICSEARCH_INDEX)
    print(f"Document count: {count['count']}")
    
    # Sample search
    result = await es.search(
        index=settings.ELASTICSEARCH_INDEX,
        body={
            "query": {"match": {"title": "toy story"}},
            "size": 3
        }
    )
    
    print(f"\nSample search for 'toy story':")
    for hit in result['hits']['hits']:
        doc = hit['_source']
        print(f"  - {doc['title']} (Score: {hit['_score']:.2f})")


async def main():
    """Main indexing workflow."""
    print("=" * 60)
    print("Movie Indexing Script - PostgreSQL → Elasticsearch")
    print("=" * 60)
    print()
    
    try:
        # Step 1: Create index
        await create_index()
        print()
        
        # Step 2: Index movies
        await index_movies()
        print()
        
        # Step 3: Verify
        await verify_index()
        
        print()
        print("=" * 60)
        print("✓ Indexing completed successfully!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n✗ Error during indexing: {e}")
        import traceback
        traceback.print_exc()
    finally:
        await close_es_client()


if __name__ == "__main__":
    asyncio.run(main())
