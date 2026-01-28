"""
Test script for personalized search and comparison.

This script tests:
1. Personalized search for different users
2. Comparison between unpersonalized and personalized results
3. Signal values and explainability
"""

import asyncio
import httpx


BASE_URL = "http://localhost:8000/api/v1"


async def test_personalized_search():
    """Test personalized search for sample users."""
    print("=" * 80)
    print("TESTING PERSONALIZED SEARCH")
    print("=" * 80)
    
    # Test cases: different users with different preferences
    test_cases = [
        {
            "user_id": 42,
            "query": "space action",
            "description": "User #42 (loves Action/Comedy/Drama) searching 'space action'"
        },
        {
            "user_id": 13,
            "query": "space",
            "description": "User #13 searching 'space'"
        },
        {
            "user_id": 200,
            "query": "toy story",
            "description": "User #200 (loves Action/Drama/Adventure) searching 'toy story'"
        }
    ]
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        for test_case in test_cases:
            print(f"\n{'=' * 80}")
            print(f"Test: {test_case['description']}")
            print(f"{'=' * 80}\n")
            
            try:
                # Make personalized search request
                response = await client.get(
                    f"{BASE_URL}/search/personalized",
                    params={
                        "user_id": test_case["user_id"],
                        "q": test_case["query"],
                        "size": 5,
                        "candidate_size": 50,
                        "include_explanation": True
                    }
                )
                response.raise_for_status()
                data = response.json()
                
                # Display results
                print(f"Query: '{data['query']}'")
                print(f"User ID: {data['user_id']}")
                print(f"Message: {data['message']}\n")
                print(f"Top {len(data['results'])} Personalized Results:")
                print("-" * 80)
                
                for i, result in enumerate(data['results'], 1):
                    movie = result['movie']
                    signals = result.get('signals', {})
                    
                    print(f"\n{i}. {movie['title']}")
                    print(f"   Genres: {', '.join(movie['genres'])}")
                    print(f"   Final Score: {result['final_score']:.3f}")
                    print(f"   Signals:")
                    print(f"     • ES Relevance: {signals.get('es_relevance', 0):.3f} (weight: 0.5)")
                    print(f"     • Genre Match: {signals.get('genre_match', 0):.3f} (weight: 0.3)")
                    print(f"     • Recent Similarity: {signals.get('recent_similarity', 0):.3f} (weight: 0.1)")
                    print(f"     • Popularity: {signals.get('popularity', 0):.3f} (weight: 0.1)")
                    
                    if result.get('explanation'):
                        print(f"   Explanation: {result['explanation']}")
                
                print("\n" + "=" * 80)
                
            except httpx.HTTPError as e:
                print(f"❌ Error: {e}")
                if hasattr(e, 'response') and e.response is not None:
                    print(f"Response: {e.response.text}")


async def test_comparison():
    """Test comparison between unpersonalized and personalized search."""
    print("\n" + "=" * 80)
    print("TESTING COMPARISON ENDPOINT")
    print("=" * 80)
    
    # Test with User #42 (Action/Comedy lover)
    user_id = 42
    query = "space adventure"
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            print(f"\nComparing unpersonalized vs personalized search")
            print(f"User: {user_id}")
            print(f"Query: '{query}'")
            print("-" * 80)
            
            response = await client.get(
                f"{BASE_URL}/search/compare",
                params={
                    "user_id": user_id,
                    "q": query,
                    "size": 10,
                    "candidate_size": 50
                }
            )
            response.raise_for_status()
            data = response.json()
            
            # Display user context
            print(f"\nUser Context:")
            user_ctx = data['user_context']
            print(f"  Top Genres: {', '.join(user_ctx['top_genres'])}")
            print(f"  Activity Level: {user_ctx['activity_level']}")
            print(f"  Total Ratings: {user_ctx['total_ratings']}")
            print(f"  Average Rating: {user_ctx['average_rating']:.2f}")
            
            # Display comparison summary
            print(f"\n{data['comparison_summary']['message']}")
            print(f"Average Genre Match Score: {data['comparison_summary']['avg_genre_match_score']:.3f}")
            
            # Show significant position changes
            if data['comparison_summary']['significant_position_changes']:
                print(f"\nSignificant Position Changes:")
                for change in data['comparison_summary']['significant_position_changes']:
                    direction = "↑" if change['change'] > 0 else "↓"
                    print(f"  {direction} '{change['title']}'")
                    print(f"     Position: #{change['old_position']} → #{change['new_position']}")
                    print(f"     Reason: {change['reason']}")
            
            # Show side-by-side comparison
            print(f"\n{'=' * 80}")
            print(f"SIDE-BY-SIDE COMPARISON (Top 5)")
            print(f"{'=' * 80}")
            print(f"\n{'Rank':<6} {'Unpersonalized':<40} {'Personalized':<40}")
            print("-" * 86)
            
            for i in range(min(5, len(data['unpersonalized']), len(data['personalized']))):
                unpersonalized_title = data['unpersonalized'][i]['title'][:38]
                personalized = data['personalized'][i]
                personalized_title = personalized['movie']['title'][:38]
                genre_match = personalized.get('signals', {}).get('genre_match', 0)
                
                match_indicator = f" ★{genre_match:.2f}" if genre_match > 0.5 else ""
                
                print(f"{i+1:<6} {unpersonalized_title:<40} {personalized_title + match_indicator:<40}")
            
            print("\n★ = High genre match with user preferences")
            print("=" * 80)
            
        except httpx.HTTPError as e:
            print(f"❌ Error: {e}")
            if hasattr(e, 'response') and e.response is not None:
                print(f"Response: {e.response.text}")


async def test_different_users_same_query():
    """Test how different users get different results for the same query."""
    print("\n" + "=" * 80)
    print("TESTING DIFFERENT USERS, SAME QUERY")
    print("=" * 80)
    
    query = "action"
    users = [
        {"id": 42, "description": "User #42 (Action/Comedy/Drama fan)"},
        {"id": 13, "description": "User #13"},
        {"id": 200, "description": "User #200 (Action/Drama/Adventure fan)"}
    ]
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        print(f"\nQuery: '{query}'")
        print("Showing how personalization differs across users\n")
        
        all_results = {}
        
        for user in users:
            try:
                response = await client.get(
                    f"{BASE_URL}/search/personalized",
                    params={
                        "user_id": user["id"],
                        "q": query,
                        "size": 5,
                        "candidate_size": 50,
                        "include_explanation": False
                    }
                )
                response.raise_for_status()
                data = response.json()
                
                all_results[user["id"]] = {
                    "description": user["description"],
                    "message": data["message"],
                    "results": data["results"]
                }
                
            except httpx.HTTPError as e:
                print(f"❌ Error for user {user['id']}: {e}")
        
        # Display results
        if all_results:
            print(f"{'Rank':<6}", end="")
            for user_id in all_results:
                print(f"User #{user_id:<35}", end="")
            print("\n" + "-" * (6 + 35 * len(all_results)))
            
            max_results = max(len(r["results"]) for r in all_results.values())
            for i in range(max_results):
                print(f"{i+1:<6}", end="")
                for user_id, user_data in all_results.items():
                    if i < len(user_data["results"]):
                        result = user_data["results"][i]
                        title = result['movie']['title'][:32]
                        score = result['final_score']
                        print(f"{title} ({score:.2f}){'':<3}", end="")
                    else:
                        print(f"{'':<35}", end="")
                print()
            
            print("\n" + "=" * 80)
            for user_id, user_data in all_results.items():
                print(f"\n{user_data['description']}")
                print(f"  → {user_data['message']}")


async def main():
    """Run all tests."""
    print("\n")
    print("╔" + "═" * 78 + "╗")
    print("║" + " " * 20 + "PERSONALIZED SEARCH TEST SUITE" + " " * 28 + "║")
    print("╚" + "═" * 78 + "╝")
    
    try:
        # Test 1: Personalized search for different users
        await test_personalized_search()
        
        # Test 2: Comparison endpoint
        await test_comparison()
        
        # Test 3: Different users, same query
        await test_different_users_same_query()
        
        print("\n✅ All tests completed!")
        
    except Exception as e:
        print(f"\n❌ Test suite failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
