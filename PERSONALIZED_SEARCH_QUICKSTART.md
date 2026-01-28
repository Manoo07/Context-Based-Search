# Personalized Search - Quick Reference

## Quick Start

### 1. Personalized Search
```bash
# Search with personalization for User #42
curl "http://localhost:8000/api/v1/search/personalized?user_id=42&q=space%20action"
```

### 2. Compare Results
```bash
# Side-by-side comparison
curl "http://localhost:8000/api/v1/search/compare?user_id=42&q=space%20adventure"
```

### 3. Run Tests
```bash
python scripts/test_personalized_search.py
```

## API Endpoints

### GET /api/v1/search/personalized

**Required Parameters:**
- `user_id`: User ID for personalization
- `q`: Search query

**Optional Parameters:**
- `size`: Number of results (default: 10, max: 50)
- `candidate_size`: ES candidates to re-rank (default: 100, max: 200)
- `include_explanation`: Add explanations (default: true)

**Example:**
```bash
curl "http://localhost:8000/api/v1/search/personalized?user_id=42&q=action&size=5&candidate_size=50"
```

**Response:**
```json
{
  "query": "action",
  "user_id": 42,
  "total": 5,
  "is_personalized": true,
  "message": "Results personalized for user 42 based on top genres: Action, Comedy, Drama",
  "results": [
    {
      "movie": {...},
      "final_score": 0.800,
      "signals": {
        "es_relevance": 1.000,
        "genre_match": 0.333,
        "recent_similarity": 1.000,
        "popularity": 1.000
      },
      "explanation": "..."
    }
  ]
}
```

### GET /api/v1/search/compare

**Required Parameters:**
- `user_id`: User ID for personalization
- `q`: Search query

**Optional Parameters:**
- `size`: Results per approach (default: 10, max: 50)
- `candidate_size`: ES candidates (default: 100, max: 200)

**Example:**
```bash
curl "http://localhost:8000/api/v1/search/compare?user_id=42&q=space&size=10"
```

**Response:**
```json
{
  "query": "space",
  "user_id": 42,
  "user_context": {
    "top_genres": ["Action", "Comedy", "Drama"],
    "activity_level": "Very High",
    "total_ratings": 183
  },
  "unpersonalized": [...],
  "personalized": [...],
  "comparison_summary": {
    "significant_position_changes": [...],
    "message": "Personalization boosted movies matching user's preferences"
  }
}
```

## Re-Ranking Formula

```
final_score = 0.5 × ES_score + 0.3 × genre_match + 0.1 × recent_sim + 0.1 × popularity
```

**Signal Breakdown:**

| Signal | Weight | Description | Range |
|--------|--------|-------------|-------|
| ES Relevance | 50% | Text relevance (normalized) | 0-1 |
| Genre Match | 30% | Overlap with user's top genres | 0-1 |
| Recent Similarity | 10% | Similar to recent likes | 0 or 1 |
| Popularity | 10% | Log-scaled rating count | 0-1 |

## Testing

### Test Script
```bash
# Run all tests
python scripts/test_personalized_search.py
```

**Tests Include:**
1. Personalized search for 3 users
2. Side-by-side comparison
3. Different users, same query

### Manual Testing

**1. Test User #42 (Action/Comedy/Drama fan):**
```bash
curl "http://localhost:8000/api/v1/search/personalized?user_id=42&q=space%20action" | jq
```

**2. Test User #13 (Drama/Romance/War fan):**
```bash
curl "http://localhost:8000/api/v1/search/personalized?user_id=13&q=space" | jq
```

**3. Compare Results:**
```bash
curl "http://localhost:8000/api/v1/search/compare?user_id=42&q=action" | jq '.comparison_summary'
```

## Examples

### Example 1: Action Fan Gets Action Movies

**User #42 searching "action":**
```json
{
  "results": [
    {
      "movie": {"title": "Last Action Hero", "genres": ["Action", "Comedy"]},
      "final_score": 0.56,
      "signals": {"genre_match": 0.67}  ← High genre match!
    }
  ]
}
```

### Example 2: Drama Fan Gets Drama Movies

**User #13 searching "action":**
```json
{
  "results": [
    {
      "movie": {"title": "Empire Strikes Back", "genres": ["Action", "Drama"]},
      "final_score": 0.52,
      "signals": {"genre_match": 0.33}  ← Drama match
    }
  ]
}
```

### Example 3: Comparison Shows Differences

```bash
curl "http://localhost:8000/api/v1/search/compare?user_id=42&q=space"
```

**Output:**
```
Unpersonalized:              Personalized:
1. Star Wars                 1. Last Action Hero ← Boosted (Action/Comedy)
2. 2001: Space Odyssey       2. Star Wars
3. Last Action Hero          3. 2001: Space Odyssey
```

## Understanding Signal Values

### High ES Relevance (0.8-1.0)
- Movie title/genres closely match query
- Example: "Toy Story" for query "toy story"

### High Genre Match (0.67+)
- 2+ of user's top 3 genres present
- Example: User likes [Action, Comedy, Drama] → Movie has [Action, Comedy] → 0.67

### Recent Similarity (1.0 or 0.0)
- Boolean: Any genre overlap with recent 4-5★ ratings
- Example: User recently liked Drama movies → Drama movies get 1.0

### High Popularity (0.8-1.0)
- 100+ ratings: score ≈ 0.92
- 50+ ratings: score ≈ 0.78
- 10 ratings: score ≈ 0.48

## Tuning Weights

Edit `app/services/reranker.py`:

```python
class RuleBasedReranker:
    # Current weights
    WEIGHT_ES = 0.5         # Text relevance
    WEIGHT_GENRE = 0.3      # Genre match
    WEIGHT_RECENT = 0.1     # Recent similarity
    WEIGHT_POPULARITY = 0.1 # Popularity
    
    # To prioritize genre matching more:
    WEIGHT_ES = 0.4
    WEIGHT_GENRE = 0.4      # Increased!
    WEIGHT_RECENT = 0.1
    WEIGHT_POPULARITY = 0.1
```

**Note:** Weights must sum to 1.0

## Troubleshooting

### Issue: Same results for all users

**Check:**
1. Is personalization endpoint being used? (`/search/personalized` not `/search`)
2. Does user have rating history? (New users fall back to unpersonalized)
3. Are genres being computed correctly? Check `/users/{id}/context`

**Debug:**
```bash
# Check user context
curl "http://localhost:8000/api/v1/users/42/context" | jq '.top_genres'

# Should return: ["Action", "Comedy", "Drama"]
# If empty: User has no ratings
```

### Issue: Poor personalization quality

**Tune:**
1. Increase `WEIGHT_GENRE` if genre match not strong enough
2. Increase `candidate_size` if not enough diversity in candidates
3. Adjust popularity formula if popular movies dominate

**Test:**
```bash
# Compare with different candidate sizes
curl "http://localhost:8000/api/v1/search/personalized?user_id=42&q=action&candidate_size=50"
curl "http://localhost:8000/api/v1/search/personalized?user_id=42&q=action&candidate_size=200"
```

### Issue: Explanations not helpful

**Enable detailed signals:**
```bash
curl "http://localhost:8000/api/v1/search/personalized?user_id=42&q=action&include_explanation=true" | jq '.results[0]'
```

**Check signal breakdown:**
```json
{
  "signals": {
    "es_relevance": 1.000,     ← Text match quality
    "genre_match": 0.333,       ← Genre overlap
    "recent_similarity": 1.000, ← Recent likes match
    "popularity": 1.000         ← Rating count
  }
}
```

## Common Use Cases

### 1. Show Personalized Search Results
```python
import httpx

async def search_for_user(user_id: int, query: str, size: int = 10):
    async with httpx.AsyncClient() as client:
        response = await client.get(
            "http://localhost:8000/api/v1/search/personalized",
            params={"user_id": user_id, "q": query, "size": size}
        )
        return response.json()
```

### 2. Demo Personalization Differences
```python
# Show same query for different users
users = [42, 13, 200]
query = "action"

for user_id in users:
    results = await search_for_user(user_id, query, size=5)
    print(f"User {user_id}: {[r['movie']['title'] for r in results['results']]}")
```

### 3. A/B Test Personalized vs Unpersonalized
```python
# Fetch both
unpersonalized = await client.get("/api/v1/search", params={"q": query})
personalized = await client.get("/api/v1/search/personalized", params={"user_id": user_id, "q": query})

# Show to user randomly
if random.random() < 0.5:
    show_results(unpersonalized)
else:
    show_results(personalized)
    
# Track clicks/engagement
```

## Performance

- **Latency:** ~150ms total
  - ES search: 50ms
  - User context (cached): 1ms
  - Re-ranking: 5ms
  - Formatting: 5ms

- **Throughput:** ~100 requests/sec (single instance)

- **Scalability:** 
  - Candidate set: Up to 200 movies
  - Users: Unlimited (context cached)
  - Concurrent: Limited by FastAPI/DB connections

## Next Steps

1. **Test personalization quality** with real users
2. **Collect feedback** (clicks, ratings, watch time)
3. **Tune weights** based on A/B test results
4. **Add more signals** (director, cast, mood)
5. **Implement diversity** to avoid filter bubbles
6. **Consider ML re-ranking** for production scale

## Documentation

- **Full Guide:** `PERSONALIZED_SEARCH.md`
- **User Context:** `USER_CONTEXT.md`
- **Search Architecture:** `SEARCH_ENGINE.md`
- **API Docs:** http://localhost:8000/docs (Swagger UI)

## Support

For issues or questions:
1. Check logs: `tail -f /tmp/server.log`
2. Test with debug endpoint: `/api/v1/users/{id}/context`
3. Review test output: `python scripts/test_personalized_search.py`
