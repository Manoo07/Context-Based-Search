"""
Test script for user context API.
"""
import asyncio
import sys
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))

from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import AsyncSessionLocal
from app.services.user_context import UserContextService


async def test_user_contexts():
    """Test user context generation for sample users."""
    
    print("=" * 80)
    print("USER CONTEXT TEST - Analyzing User Rating Patterns")
    print("=" * 80)
    print()
    
    # Test with a few sample users
    test_users = [1, 42, 13, 100, 200]
    
    async with AsyncSessionLocal() as session:
        for user_id in test_users:
            print(f"\n{'=' * 80}")
            print(f"USER #{user_id}")
            print("=" * 80)
            
            context = await UserContextService.get_user_context(session, user_id)
            
            if not context:
                print(f"❌ User {user_id} not found")
                continue
            
            # Display context
            print(f"\n📊 DEMOGRAPHICS")
            print(f"   Username: {context.username}")
            print(f"   Age: {context.age} | Gender: {context.gender}")
            print(f"   Occupation: {context.occupation}")
            
            print(f"\n🎬 TOP GENRES (Preferences)")
            for i, genre in enumerate(context.top_genres, 1):
                print(f"   {i}. {genre}")
            
            print(f"\n❤️  RECENT LIKES (4-5 Star Ratings)")
            for i, like in enumerate(context.recent_likes[:5], 1):
                genres_str = ", ".join(like.genres)
                print(f"   {i}. {like.title}")
                print(f"      ⭐ Rating: {like.rating} | Genres: {genres_str}")
            
            print(f"\n📈 ACTIVITY METRICS")
            print(f"   Activity Level: {context.activity_level}")
            print(f"   Total Ratings: {context.total_ratings}")
            print(f"   Average Rating: {context.average_rating}")
            
            print(f"\n📊 RATING DISTRIBUTION")
            for star in range(5, 0, -1):
                count = context.rating_distribution[star]
                bar = "█" * (count // 2)  # Scale down for display
                print(f"   {star}⭐: {bar} ({count})")
            
            print()
    
    print("\n" + "=" * 80)
    print("✅ All user context tests completed!")
    print("=" * 80)
    print()
    print("KEY INSIGHTS:")
    print("- Top genres are weighted by ratings (5⭐ = +2, 4⭐ = +1, 3⭐ = 0, 2⭐ = -1, 1⭐ = -2)")
    print("- Recent likes show movies rated 4-5 stars (most recent first)")
    print("- Activity level based on total ratings (Low < 20, Medium < 50, High < 100)")
    print("- This data can power personalized recommendations!")
    print()


async def test_api_format():
    """Test API response format."""
    print("\n" + "=" * 80)
    print("API RESPONSE FORMAT TEST")
    print("=" * 80)
    print()
    
    async with AsyncSessionLocal() as session:
        context = await UserContextService.get_user_context(session, 42)
        
        if context:
            print("Sample API Response (GET /api/v1/users/42/context):")
            print()
            print("{")
            print(f'  "user_id": {context.user_id},')
            print(f'  "username": "{context.username}",')
            print(f'  "age": {context.age},')
            print(f'  "gender": "{context.gender}",')
            print(f'  "occupation": "{context.occupation}",')
            print(f'  "top_genres": {context.top_genres},')
            print(f'  "recent_likes": [')
            for i, like in enumerate(context.recent_likes[:3]):
                comma = "," if i < 2 else ""
                print(f'    {{ "movie_id": {like.movie_id}, "title": "{like.title}", "rating": {like.rating} }}{comma}')
            print(f'  ],')
            print(f'  "activity_level": "{context.activity_level}",')
            print(f'  "total_ratings": {context.total_ratings},')
            print(f'  "average_rating": {context.average_rating}')
            print("}")
            print()


async def main():
    """Main test function."""
    try:
        await test_user_contexts()
        await test_api_format()
    except Exception as e:
        print(f"\n❌ Error during testing: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
