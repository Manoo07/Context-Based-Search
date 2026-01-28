# Elasticsearch Movie Search - Documentation

## Overview

A production-ready **text-based movie search engine** using Elasticsearch 8.11. This system provides fast, relevance-ranked movie retrieval based on textual queries.

### What This IS

✅ **Fast text-based retrieval engine**
- Understands text queries ("space action", "romantic comedy")
- Ranks by textual relevance (Elasticsearch _score)
- Sub-second response times

✅ **Candidate generation**
- Returns 50-200 results (configurable)
- Provides large candidate set for later re-ranking
- Good at **recall** (finding relevant movies)

✅ **Genre filtering**
- Filter by one or multiple genres
- Exact match on genre keywords

### What This IS NOT

❌ **Not personalized recommendations**
- Does NOT use user preferences
- Does NOT use collaborative filtering
- Does NOT use user embeddings
- Results are the same for all users

❌ **Not heavy ML scoring**
- No deep learning models
- No neural search (yet)
- Simple text relevance scoring

---

## Architecture

```
┌─────────────────┐
│   User Query    │ 
│ "space action"  │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  FastAPI         │
│  /api/v1/search │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ MovieSearch     │
│ Service         │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Elasticsearch   │
│ movies index    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Ranked Results  │
│ (50-200 movies) │
└─────────────────┘
```

---

## Index Mapping

### Movies Index

**Text Fields:**
- `title` → analyzed text with 3x boost
- `title.raw` → raw text with 2x boost  
- `title.keyword` → exact match
- `genres` → keyword array (exact match)

**Numeric Fields:**
- `movie_id` → integer (database join key)
- `release_year` → integer
- `popularity` → float (normalized rating count)
- `rating_count` → integer
- `average_rating` → float (1-5 stars)

---

## API Endpoints

### 1. Search Movies

**GET** `/api/v1/search`

Search for movies using text query with optional filters.

**Query Parameters:**

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `q` | string | required | Search query (e.g., "space action") |
| `genres` | array | optional | Filter by genres |
| `size` | int | 50 | Number of results (1-200) |
| `boost_popular` | bool | true | Boost popular movies |
| `boost_highly_rated` | bool | false | Boost highly-rated movies |

**Example Requests:**

```bash
# Basic search
curl "http://localhost:8000/api/v1/search?q=space+action"

# With genre filter
curl "http://localhost:8000/api/v1/search?q=action&genres=Action&genres=Sci-Fi"

# Limited results
curl "http://localhost:8000/api/v1/search?q=star+wars&size=10"

# With boosts
curl "http://localhost:8000/api/v1/search?q=comedy&boost_popular=true&boost_highly_rated=true"
```

**Example Response:**

```json
{
  "query": "space action",
  "total": 15,
  "is_personalized": false,
  "message": "These are unpersonalized search results based on text relevance.",
  "results": [
    {
      "movie_id": 50,
      "title": "Star Wars (1977)",
      "genres": ["Action", "Adventure", "Sci-Fi"],
      "release_year": 1977,
      "popularity": 5.83,
      "rating_count": 583,
      "average_rating": 4.36,
      "relevance_score": 29.12
    }
  ]
}
```

### 2. Search Suggestions

**GET** `/api/v1/search/suggest`

Get auto-complete suggestions for search queries.

**Query Parameters:**

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `q` | string | required | Partial query (min 2 chars) |
| `size` | int | 5 | Number of suggestions (1-20) |

**Example:**

```bash
curl "http://localhost:8000/api/v1/search/suggest?q=star"
```

---

## Search Strategy

### Multi-Field Matching

```python
{
  "multi_match": {
    "query": "space action",
    "fields": [
      "title^3.0",      # Heavy weight on title
      "title.raw^2.0",  # Exact matches
      "genres"          # Light weight on genres
    ],
    "type": "best_fields",
    "fuzziness": "AUTO"  # Typo tolerance
  }
}
```

### Boosting Functions

**Popularity Boost:**
```python
{
  "field_value_factor": {
    "field": "popularity",
    "factor": 1.2,
    "modifier": "log1p"
  }
}
```

**Rating Boost:**
```python
{
  "field_value_factor": {
    "field": "average_rating",
    "factor": 0.5,
    "modifier": "none"
  }
}
```

---

## Indexing Workflow

### 1. Create/Update Index

```bash
cd /Users/mboinapally/Developer/OSI\ Digital/Context\ Search/Backend
source venv/bin/activate
python scripts/index_movies.py
```

**What it does:**
1. Drops existing `movies` index
2. Creates new index with proper mapping
3. Fetches movies from PostgreSQL
4. Calculates popularity scores from ratings
5. Bulk indexes all 1,682 movies
6. Refreshes index

**Output:**
```
============================================================
Movie Indexing Script - PostgreSQL → Elasticsearch
============================================================

Creating index: movies
✓ Index created successfully

Fetching movie statistics...
✓ Statistics fetched for 1682 movies
Fetching movies from database...
✓ Found 1682 movies
Indexing movies to Elasticsearch...
✓ Indexed 1682 movies successfully
✓ Index refreshed

Index exists: True
Document count: 1682

Sample search for 'toy story':
  - Toy Story (1995) (Score: 12.78)
  - Philadelphia Story, The (1940) (Score: 5.49)
  - Story of Xinghua, The (1993) (Score: 5.49)

============================================================
✓ Indexing completed successfully!
============================================================
```

### 2. When to Re-index

- After adding new movies to PostgreSQL
- After updating movie metadata
- After rating statistics change significantly
- To modify index mapping (requires full re-index)

---

## Testing

### Run Test Suite

```bash
python scripts/test_search.py
```

**Test Cases:**
1. **"space action"** - Multi-word query
2. **"toy story"** - Exact title match
3. **"romantic" + Romance filter** - Genre filtering
4. **"star" with boosts** - Popularity/rating boost
5. **"horror" + Horror filter** - Horror movies

---

## Candidate Set Size Strategy

### Why 50-200 Results?

| Stage | Responsibility | Size |
|-------|---------------|------|
| **Elasticsearch** | Recall (find all relevant) | 50-200 |
| **Re-ranker** | Precision (perfect order) | 10-20 |
| **User Display** | Final results | 10 |

**Benefits:**
- ES is fast at retrieval
- ML models are slow at scoring
- Cast wide net, then refine

---

## Performance

### Benchmarks

- **Index size:** 1,682 movies = ~2.5 MB
- **Query time:** 10-50ms average
- **Indexing time:** ~2 seconds (full re-index)

### Optimization Tips

1. **Tune `size` parameter**
   - Smaller = faster but less recall
   - Larger = slower but better recall

2. **Use genre filters**
   - Pre-filters before scoring
   - Dramatically reduces search space

3. **Disable boosts for speed**
   - Function scores add overhead
   - Use only when necessary

---

## Swagger Documentation

Access interactive API docs:

🌐 **http://localhost:8000/docs**

**Features:**
- Try out search queries
- See response schemas
- View example requests/responses
- Test different parameters

---

## Next Steps

### Future Enhancements

1. **Semantic Search**
   - Add vector embeddings
   - Use neural search for meaning
   - Combine with text search (hybrid)

2. **Personalization**
   - Re-rank results by user preferences
   - Use collaborative filtering scores
   - Inject user embeddings

3. **Analytics**
   - Track search queries
   - Log click-through rates
   - A/B test ranking algorithms

4. **Auto-complete**
   - Enhance suggestions endpoint
   - Use completion suggester
   - Add prefix queries

---

## Troubleshooting

### Elasticsearch Not Running

```bash
docker-compose ps
# If not running:
docker-compose up -d elasticsearch
```

### Index Not Found

```bash
# Re-run indexing script
python scripts/index_movies.py
```

### No Results

- Check query spelling
- Try broader terms
- Remove genre filters
- Lower `min_score` threshold

### Slow Queries

- Reduce `size` parameter
- Disable boost functions
- Add genre filters
- Check ES cluster health

---

## Files Created

### Configuration
- `app/core/elasticsearch.py` - ES client setup
- `app/search/mappings.py` - Index mapping definition

### Services
- `app/search/service.py` - Search business logic

### API
- `app/api/routes/search.py` - Search endpoints

### Scripts
- `scripts/index_movies.py` - Indexing workflow
- `scripts/test_search.py` - Test suite

### Infrastructure
- `docker-compose.yml` - Added Elasticsearch container

---

## Summary

✅ **Elasticsearch 8.11** running in Docker
✅ **1,682 movies** indexed with metadata
✅ **Multi-field search** with fuzzy matching
✅ **Genre filtering** support
✅ **Popularity/rating boosts** optional
✅ **50-200 candidate set** for re-ranking
✅ **FastAPI endpoints** with Swagger docs
✅ **Comprehensive tests** validated

**Ready for:** Next stage (re-ranking, personalization, ML models)
