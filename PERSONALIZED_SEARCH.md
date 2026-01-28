# Personalized Search with Rule-Based Re-Ranking

## Overview

The personalized search system uses **rule-based re-ranking** to personalize movie search results based on user preferences. Unlike the unpersonalized search which returns identical results for all users, this system adapts rankings based on each user's unique viewing history and genre preferences.

## How It Works

### Architecture

```
┌─────────────┐
│   User      │ searches for "space action"
│  Query      │
└──────┬──────┘
       │
       ▼
┌─────────────────────────┐
│  Elasticsearch          │
│  Text-Based Search      │ ← Retrieves 50-100 candidates
│  (Unpersonalized)       │   based on text relevance
└──────┬──────────────────┘
       │
       ▼
┌─────────────────────────┐
│  User Context Service   │
│  - Top 3 genres         │ ← Fetches user preferences
│  - Recent likes         │   from rating history
│  - Activity level       │
└──────┬──────────────────┘
       │
       ▼
┌─────────────────────────┐
│  Rule-Based Reranker    │
│  Computes 4 signals:    │
│  1. ES Relevance (50%)  │ ← Combines signals with
│  2. Genre Match (30%)   │   weighted formula
│  3. Recent Sim (10%)    │
│  4. Popularity (10%)    │
└──────┬──────────────────┘
       │
       ▼
┌─────────────────────────┐
│  Personalized Results   │
│  Top 10-20 movies       │ ← Returns ranked results
│  with explanations      │   tailored to user
└─────────────────────────┘
```

### Four Signals

The re-ranking engine computes four signals for each candidate movie:

#### 1. ES Relevance Score (Weight: 0.5)
- **What:** Normalized Elasticsearch text relevance score
- **How:** Min-max normalization of ES scores to [0, 1] range
- **Why:** Ensures search query is still the primary factor
- **Example:** Movie with ES score 15.42 normalized to 0.85 among candidates

#### 2. Genre Match Score (Weight: 0.3)
- **What:** Overlap between movie genres and user's top genres
- **Formula:** `len(overlap) / len(user_top_genres)`
- **How:** If user loves [Action, Comedy, Drama] and movie has [Action, Drama], score = 2/3 = 0.67
- **Why:** Boost movies matching user's genre preferences
- **Example:** 
  - User prefers: Action, Comedy, Drama
  - Movie: "Last Action Hero" (Action, Comedy) → score = 0.67

#### 3. Recent Similarity Score (Weight: 0.1)
- **What:** Boolean signal indicating similarity to recently liked movies
- **How:** Returns 1.0 if any genre overlap with recent 4-5 star ratings, else 0.0
- **Why:** Capture recent taste changes (e.g., user recently enjoying comedies)
- **Example:** User recently rated "Pulp Fiction" (Crime, Drama) 5-stars. Movies with Drama genre get boost.

#### 4. Popularity Score (Weight: 0.1)
- **What:** Movie popularity based on rating count
- **Formula:** `min(log(rating_count + 1) / 5.0, 1.0)`
- **How:** Logarithmic scaling to handle wide range of rating counts
- **Why:** Slight boost for well-known movies (quality signal)
- **Example:** 
  - Movie with 100 ratings → score ≈ 0.92
  - Movie with 10 ratings → score ≈ 0.48

### Final Score Calculation

```
final_score = 0.5 × S_es + 0.3 × S_genre + 0.1 × S_recent + 0.1 × S_popularity
```

**Weight Rationale:**
- **50% ES:** Keep text relevance as primary factor (user searched for something specific)
- **30% Genre:** Strong personalization based on long-term preferences
- **10% Recent:** Capture recent taste trends
- **10% Popularity:** Slight quality signal

## API Endpoints

### 1. Personalized Search

**Endpoint:** `GET /api/v1/search/personalized`

**Parameters:**
- `user_id` (required): User ID for personalization
- `q` (required): Search query (e.g., "space action")
- `size` (default: 10): Number of final results to return
- `candidate_size` (default: 100): Number of ES candidates to re-rank
- `include_explanation` (default: true): Include explanations

**Example Request:**
```bash
curl "http://localhost:8000/api/v1/search/personalized?user_id=42&q=space%20action&size=5"
```

**Example Response:**
```json
{
  "query": "space action",
  "user_id": 42,
  "total": 5,
  "is_personalized": true,
  "message": "Results personalized for user 42 based on top genres: Action, Comedy, Drama",
  "results": [
    {
      "movie": {
        "movie_id": 98,
        "title": "Pulp Fiction (1994)",
        "genres": ["Crime", "Drama"],
        "popularity": 5.83,
        "average_rating": 4.36
      },
      "final_score": 0.800,
      "original_score": 19.23,
      "signals": {
        "es_relevance": 1.000,
        "genre_match": 0.333,
        "recent_similarity": 1.000,
        "popularity": 1.000
      },
      "signal_weights": {
        "es_relevance": 0.5,
        "genre_match": 0.3,
        "recent_similarity": 0.1,
        "popularity": 0.1
      },
      "explanation": "'Pulp Fiction (1994)' ranked high because it is highly relevant to your search query (score: 1.00), similar to movies you recently liked, popular among users."
    }
  ]
}
```

### 2. Comparison Endpoint

**Endpoint:** `GET /api/v1/search/compare`

**Purpose:** Side-by-side comparison of unpersonalized vs personalized results

**Parameters:**
- `user_id` (required): User ID for personalization
- `q` (required): Search query
- `size` (default: 10): Number of results per approach
- `candidate_size` (default: 100): ES candidate pool size

**Example Request:**
```bash
curl "http://localhost:8000/api/v1/search/compare?user_id=42&q=space%20adventure"
```

**Example Response:**
```json
{
  "query": "space adventure",
  "user_id": 42,
  "user_context": {
    "top_genres": ["Action", "Comedy", "Drama"],
    "activity_level": "Very High",
    "total_ratings": 183,
    "average_rating": 3.73
  },
  "unpersonalized": [
    {"movie_id": 50, "title": "Star Wars (1977)", "relevance_score": 15.42}
  ],
  "personalized": [
    {
      "movie": {"movie_id": 50, "title": "Star Wars (1977)"},
      "final_score": 0.85,
      "signals": {"es_relevance": 0.82, "genre_match": 0.67, ...}
    }
  ],
  "comparison_summary": {
    "user_top_genres": ["Action", "Comedy", "Drama"],
    "avg_genre_match_score": 0.45,
    "significant_position_changes": [
      {
        "title": "Last Action Hero (1993)",
        "old_position": 8,
        "new_position": 2,
        "change": 6,
        "reason": "genre match"
      }
    ],
    "message": "Personalization boosted movies matching user's preferences: Action, Comedy, Drama"
  }
}
```

## Testing

Run the comprehensive test suite:

```bash
python scripts/test_personalized_search.py
```

**Test Coverage:**
1. Personalized search for 3 different users
2. Side-by-side comparison (unpersonalized vs personalized)
3. Same query, different users (shows personalization differences)

**Sample Test Output:**
```
User #42 (Action/Comedy fan) searching "space action":
1. Pulp Fiction (1994) - Drama/Crime - Score: 0.800
   Genre Match: 0.333 (Drama matches user preferences)
   
2. Last Action Hero (1993) - Action/Comedy - Score: 0.534
   Genre Match: 0.667 (67% of user's favorite genres)

User #13 (Drama/Romance fan) searching "space action":
1. 2001: A Space Odyssey (1968) - Drama/Sci-Fi - Score: 0.800
   Genre Match: 0.333 (Drama matches user preferences)
```

## Examples

### Example 1: Action Fan vs Drama Fan

**Scenario:** Two users search for "space"

**User #42 (Action/Comedy/Drama fan):**
```
Top Results:
1. Last Action Hero (1993) - Action/Comedy ← Boosted by genre match
2. Star Wars (1977) - Action/Adventure
3. 2001: A Space Odyssey (1968) - Drama/Sci-Fi
```

**User #13 (Drama/Romance/War fan):**
```
Top Results:
1. 2001: A Space Odyssey (1968) - Drama/Sci-Fi ← Boosted by genre match
2. Space Jam (1996) - Comedy/Adventure
3. Spice World (1997) - Comedy/Musical
```

**Insight:** Same query, completely different personalized rankings!

### Example 2: Understanding Signal Breakdown

**Movie:** "Last Action Hero" for User #42

```
Signals:
  ES Relevance: 0.305 (moderately relevant to "space action")
  Genre Match:  0.667 (matches Action + Comedy = 2/3 of user's top genres)
  Recent Sim:   1.000 (similar to recently liked movies)
  Popularity:   0.819 (popular movie with many ratings)

Final Score = 0.5×0.305 + 0.3×0.667 + 0.1×1.0 + 0.1×0.819
            = 0.153 + 0.200 + 0.100 + 0.082
            = 0.534
```

**Explanation:** Despite moderate text relevance (0.305), the movie ranked high (0.534) due to strong genre match (0.667) and similarity to recent likes.

### Example 3: Why Personalization Matters

**Query:** "action"
**Unpersonalized Top 5:** Same for ALL users
1. Pulp Fiction
2. Last Action Hero
3. Star Wars
4. Die Hard
5. Terminator

**Personalized for User #42 (Action/Comedy):**
1. Pulp Fiction (has Drama, recent like)
2. Last Action Hero (Action + Comedy = perfect match!)
3. Get Shorty (Comedy match)
4. Star Trek (Action match)
5. Chain Reaction (Action match)

**Personalized for User #13 (Drama/Romance):**
1. Pulp Fiction (Drama match)
2. Empire Strikes Back (has Drama elements)
3. Titanic (Drama + Romance = perfect match!)
4. Return of the Jedi
5. Star Wars

**Key Difference:** User #42 sees more comedies, User #13 sees more dramas!

## Implementation Details

### Key Components

**1. Reranker Service** (`app/services/reranker.py`)
```python
class RuleBasedReranker:
    WEIGHT_ES = 0.5
    WEIGHT_GENRE = 0.3
    WEIGHT_RECENT = 0.1
    WEIGHT_POPULARITY = 0.1
    
    def rerank(self, search_results, user_context, include_signals=True):
        # Compute signals for each candidate
        # Combine with weighted formula
        # Sort by final score
        # Return top N with explanations
```

**2. API Routes** (`app/api/routes/search.py`)
- `/search/personalized`: Personalized search endpoint
- `/search/compare`: Comparison endpoint

**3. User Context** (`app/services/user_context.py`)
- Fetches user's top genres (from weighted ratings)
- Extracts recent likes (4-5 star ratings)
- Provides activity level

### Performance

- **Candidate Set:** 100 movies (configurable)
- **Final Results:** 10-20 movies (configurable)
- **Latency:** ~150ms total
  - ES search: ~50ms
  - User context: ~1ms (cached)
  - Re-ranking: ~5ms
  - Response formatting: ~5ms

### Scalability

**Current Approach:**
- In-memory re-ranking (fast for 100 candidates)
- No pre-computation needed
- Suitable for up to 1000 candidates

**Future Optimizations:**
- Batch re-ranking for multiple users
- Candidate pruning (filter by genre before re-ranking)
- Approximate nearest neighbor for recent similarity
- Model-based scoring (learn weights from feedback)

## Benefits

### 1. Explainability
Every result includes:
- Individual signal values
- Signal weights used
- Human-readable explanation

**Example:**
```
"'Last Action Hero' ranked high because it matches 67% of your 
favorite genres, similar to movies you recently liked, and is 
popular among users."
```

### 2. Simplicity
- Rule-based (no ML training needed)
- Easy to debug and tune
- Transparent to users

### 3. Demo-Friendly
- Side-by-side comparison endpoint
- Clear visual differences between users
- Works immediately with historical data

### 4. Flexibility
- Easy to adjust weights
- Easy to add new signals
- Can A/B test different configurations

## Limitations

### 1. Cold Start
- New users (no ratings) fall back to unpersonalized search
- Solution: Use demographic-based defaults or popular items

### 2. Filter Bubble
- Users may miss diverse content outside their preferences
- Solution: Add diversity/exploration signals (random boost)

### 3. Fixed Weights
- Weights are static across all users
- Solution: Learn per-user weights from implicit feedback

### 4. Limited Signals
- Only uses 4 signals (ES, genre, recent, popularity)
- Solution: Add more signals (director, cast, release date, mood)

## Future Enhancements

### 1. Dynamic Weight Learning
Learn optimal weights from user feedback:
```python
# Track clicks, watch time, ratings
weights = learn_weights_from_feedback(user_id)
final_score = compute_weighted_score(signals, weights)
```

### 2. Additional Signals
- **Director/Cast Match:** Boost movies with favorite directors/actors
- **Temporal Signal:** Prefer newer movies or classics based on user history
- **Mood Signal:** Match user's current mood (action craving vs. relaxing drama)
- **Social Signal:** Boost movies popular among similar users

### 3. Neural Re-Ranking
Replace rule-based with learned model:
```python
# Train neural network to predict user preferences
model.fit(user_context, movie_features, rating)
final_score = model.predict(user_context, movie_features)
```

### 4. Diversity Injection
Add exploration to avoid filter bubbles:
```python
# Inject 20% diverse content
diverse_movies = sample_by_mmr(candidates, k=2)
final_results = top_n_personalized + diverse_movies
```

## Comparison with Other Approaches

| Approach | Complexity | Explainability | Cold Start | Personalization |
|----------|-----------|---------------|-----------|----------------|
| **Rule-Based Re-Ranking** | Low | High ✅ | Medium | Medium |
| Collaborative Filtering | Medium | Low | Poor ❌ | High ✅ |
| Content-Based | Low | Medium | Good ✅ | Medium |
| Neural (LTR) | High | Low | Medium | High ✅ |
| Hybrid | High | Medium | Good ✅ | High ✅ |

**Our Choice:** Rule-based re-ranking offers the best balance for:
- Demo/prototype systems
- Explainable recommendations
- Quick iteration and tuning
- No ML infrastructure needed

## Conclusion

The rule-based re-ranking system successfully personalizes search results while maintaining:
- **Transparency:** Every ranking decision is explainable
- **Simplicity:** No complex ML pipeline needed
- **Effectiveness:** Clear personalization differences between users
- **Flexibility:** Easy to tune and extend

This approach is ideal for demos, MVPs, and production systems where explainability and simplicity are priorities.

---

**Next Steps:**
1. A/B test personalized vs unpersonalized search
2. Collect user feedback (clicks, ratings, watch time)
3. Tune signal weights based on feedback
4. Add diversity/exploration signals
5. Consider neural re-ranking for production scale
