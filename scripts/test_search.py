"""
Test script for Elasticsearch movie search functionality.
"""
import asyncio
import sys
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))

from app.search.service import MovieSearchService


async def test_search():
    """Test various search queries."""
    
    print("=" * 70)
    print("ELASTICSEARCH MOVIE SEARCH - TEST RESULTS")
    print("=" * 70)
    print()
    
    # Test 1: Space action movies
    print("Test 1: Search for 'space action'")
    print("-" * 70)
    results = await MovieSearchService.search_movies("space action", size=5)
    print(f"Found {len(results)} results:\n")
    for i, movie in enumerate(results, 1):
        print(f"{i}. {movie['title']}")
        print(f"   Genres: {', '.join(movie['genres'])}")
        print(f"   Score: {movie['relevance_score']:.2f} | Ratings: {movie['rating_count']} | Avg: {movie['average_rating']:.2f}")
        print()
    
    # Test 2: Toy Story
    print("\n" + "=" * 70)
    print("Test 2: Search for 'toy story'")
    print("-" * 70)
    results = await MovieSearchService.search_movies("toy story", size=3)
    print(f"Found {len(results)} results:\n")
    for i, movie in enumerate(results, 1):
        print(f"{i}. {movie['title']}")
        print(f"   Genres: {', '.join(movie['genres'])}")
        print(f"   Score: {movie['relevance_score']:.2f} | Ratings: {movie['rating_count']} | Avg: {movie['average_rating']:.2f}")
        print()
    
    # Test 3: Romance with genre filter
    print("\n" + "=" * 70)
    print("Test 3: Search for 'romantic' with Romance genre filter")
    print("-" * 70)
    results = await MovieSearchService.search_movies("romantic", genres=["Romance"], size=5)
    print(f"Found {len(results)} results:\n")
    for i, movie in enumerate(results, 1):
        print(f"{i}. {movie['title']}")
        print(f"   Genres: {', '.join(movie['genres'])}")
        print(f"   Score: {movie['relevance_score']:.2f} | Ratings: {movie['rating_count']} | Avg: {movie['average_rating']:.2f}")
        print()
    
    # Test 4: Search with popularity boost
    print("\n" + "=" * 70)
    print("Test 4: Search for 'star' with popularity boost")
    print("-" * 70)
    results = await MovieSearchService.search_with_boost(
        "star",
        boost_popular=True,
        boost_highly_rated=True,
        size=5
    )
    print(f"Found {len(results)} results:\n")
    for i, movie in enumerate(results, 1):
        print(f"{i}. {movie['title']}")
        print(f"   Genres: {', '.join(movie['genres'])}")
        print(f"   Score: {movie['relevance_score']:.2f} | Ratings: {movie['rating_count']} | Avg: {movie['average_rating']:.2f}")
        print()
    
    # Test 5: Horror movies
    print("\n" + "=" * 70)
    print("Test 5: Search for 'horror' with Horror genre filter")
    print("-" * 70)
    results = await MovieSearchService.search_movies("horror", genres=["Horror"], size=5)
    print(f"Found {len(results)} results:\n")
    for i, movie in enumerate(results, 1):
        print(f"{i}. {movie['title']}")
        print(f"   Genres: {', '.join(movie['genres'])}")
        print(f"   Score: {movie['relevance_score']:.2f} | Ratings: {movie['rating_count']} | Avg: {movie['average_rating']:.2f}")
        print()
    
    print("=" * 70)
    print("✓ All search tests completed successfully!")
    print("=" * 70)
    print()
    print("KEY OBSERVATIONS:")
    print("- Results are ranked by textual relevance (ES _score)")
    print("- These are UNPERSONALIZED results")
    print("- Elasticsearch provides candidate set (50-200 items)")
    print("- Later stages can re-rank these for personalization")
    print()


async def main():
    """Main test function."""
    from app.core.elasticsearch import close_es_client
    
    try:
        await test_search()
    except Exception as e:
        print(f"\n✗ Error during testing: {e}")
        import traceback
        traceback.print_exc()
    finally:
        await close_es_client()


if __name__ == "__main__":
    asyncio.run(main())
