# How Movie Search Works Currently

## Overview

The current search system is an **UNPERSONALIZED text-based retrieval engine** using Elasticsearch. It does NOT provide personalized recommendations yet.

## Current Architecture

```
User types: "space action"
         ↓
┌─────────────────────────────────────────┐
│  GET /api/v1/search?q=space+action      │
└─────────────────┬───────────────────────┘
                  ↓
┌─────────────────────────────────────────┐
│  MovieSearchService                      │
│  - Builds Elasticsearch query            │
│  - Multi-field matching                  │
│  - Optional boosts (popularity/rating)   │
└─────────────────┬───────────────────────┘
                  ↓
┌─────────────────────────────────────────┐
│  Elasticsearch                           │
│  - Text relevance scoring                │
│  - Fuzzy matching (typo tolerance)       │
│  - Field weighting (title > genres)      │
└─────────────────┬───────────────────────┘
                  ↓
┌─────────────────────────────────────────┐
│  Ranked Results (50-200 movies)          │
│  - Sorted by relevance score             │
│  - SAME FOR ALL USERS                    │
│  - No user preferences considered        │
└─────────────────────────────────────────┘
```

---

## How It Works Step-by-Step

### Step 1: User Query

User searches for: **"space action"**

### Step 2: Elasticsearch Query Construction

The system builds a **multi-match query**:

```json
{
  "multi_match": {
    "query": "space action",
    "fields": [
      "title^3.0",      // Title gets 3x weight
      "title.raw^2.0",  // Exact title match gets 2x weight
      "genres"          // Genres get 1x weight
    ],
    "type": "best_fields",
    "fuzziness": "AUTO"  // Handles typos like "spce" → "space"
  }
}
```

**Key Points:**
- Title is **3x more important** than genres
- Searches both title and genres
- Fuzzy matching handles typos
- All words matched (OR logic)

### Step 3: Text Relevance Scoring

Elasticsearch calculates a **relevance score** based on:

1. **Term Frequency (TF)**: How often "space" and "action" appear
2. **Inverse Document Frequency (IDF)**: How rare these terms are
3. **Field Length**: Shorter titles rank higher
4. **Field Boost**: Title matches score 3x higher

**Example Scores:**
```
"Space Jam (1996)"              → Score: 19.23
  - "Space" in title ✓
  - "Jam" != "action" ✗
  
"Lost in Space (1998)"          → Score: 19.23
  - "Space" in title ✓
  - "Action" in genres ✓
  
"2001: A Space Odyssey (1968)"  → Score: 17.03
  - "Space" in title ✓
  - No "action" ✗
```

### Step 4: Optional Boosts

**By default**, the system applies **popularity boost**:

```json
{
  "field_value_factor": {
    "field": "popularity",
    "factor": 1.2,
    "modifier": "log1p"  // Logarithmic scaling
  }
}
```

**Effect:**
- Movies with more ratings rank higher
- Prevents obscure matches from dominating
- Uses log scale so mega-hits don't overshadow everything

**Example:**
```
Star Wars (583 ratings, score 29.12) 
  → Boosted by log(1 + 5.83) ≈ 1.9x
  → Final score: 29.12

Obscure Space Movie (10 ratings, score 18.0)
  → Boosted by log(1 + 0.10) ≈ 1.04x
  → Final score: 18.7
```

### Step 5: Sorting & Return

Results are sorted by:
1. **Combined score** (text relevance × boosts)
2. **Popularity** (as tiebreaker)

Returns **50 results by default** (configurable 1-200).

---

## What The Search DOES

✅ **Fast text matching**
- Sub-50ms response time
- Handles typos automatically
- Searches title and genres

✅ **Relevance ranking**
- Title matches rank higher than genre matches
- More mentions = higher score
- Exact matches boosted

✅ **Popularity awareness**
- Well-known movies rank higher
- Prevents obscure irrelevant matches
- Logarithmic scaling prevents dominance

✅ **Genre filtering**
- Can filter to specific genres
- Example: `?q=action&genres=Action,Sci-Fi`

---

## What The Search DOES NOT DO

❌ **NOT personalized**
- User #1 and User #42 get **identical results**
- Doesn't look at user's rating history
- Doesn't consider user's favorite genres

❌ **NOT collaborative filtering**
- Doesn't use "users who liked X also liked Y"
- No user similarity calculations
- No rating-based recommendations

❌ **NOT using user context**
- Ignores the user context data we built
- Doesn't boost genres user likes
- Doesn't consider user's recent likes

❌ **NOT semantic search**
- Doesn't understand meaning
- "spaceship" won't match "space"
- No vector embeddings (yet)

---

## Example Search Results

### Query: "space action"

**Current Results (UNPERSONALIZED):**

```json
{
  "query": "space action",
  "total": 15,
  "is_personalized": false,
  "message": "These are unpersonalized search results based on text relevance.",
  "results": [
    {
      "movie_id": 90,
      "title": "Last Action Hero (1993)",
      "genres": ["Action", "Comedy"],
      "relevance_score": 19.37,
      "rating_count": 59,
      "average_rating": 2.75
    },
    {
      "movie_id": 196,
      "title": "Space Jam (1996)",
      "genres": ["Adventure", "Animation", "Children's", "Comedy", "Fantasy"],
      "relevance_score": 19.23,
      "rating_count": 93,
      "average_rating": 2.77
    },
    {
      "movie_id": 1265,
      "title": "Lost in Space (1998)",
      "genres": ["Action", "Sci-Fi", "Thriller"],
      "relevance_score": 19.23,
      "rating_count": 18,
      "average_rating": 3.17
    }
  ]
}
```

**Key Observation:**
- User #1 (likes Drama, Comedy, Sci-Fi) → Gets same results
- User #42 (likes Action, Comedy, Drama) → Gets same results
- User #200 (likes Action, Drama, Adventure) → Gets same results

**ALL USERS SEE THE SAME RESULTS!**

---

## Why This Design?

### 1. Separation of Concerns

```
Elasticsearch → RECALL (find relevant items)
     ↓
50-200 candidates
     ↓
Re-ranker → PRECISION (perfect ordering)
     ↓
10-20 personalized results
```

### 2. Speed

- Elasticsearch is **fast at text search** (10-50ms)
- ML models are **slow at scoring** (100-500ms per item)
- Better to get 50 candidates fast, then re-rank slowly

### 3. Scalability

- One search for all users (can cache aggressively)
- Personalization happens in separate layer
- Easier to A/B test different ranking strategies

---

## Current Limitations

### 1. No Personalization

**Problem:**
- User loves Sci-Fi → Still shows Action movies first
- User hates comedies → Still includes comedies

**Example:**
```
User #13 (loves Drama, Romance, War)
Searches "star"
  → Gets Star Wars (Action, Adventure, Sci-Fi)
  → Should get The Star (Drama, Romance) higher
```

### 2. No User Context Integration

**Available Data (NOT USED):**
- User's top genres
- User's recent likes
- User's activity level
- User's rating patterns

**Missed Opportunity:**
```
User #42 (loves Action, Comedy)
Searches "space"
  → Could boost Space Jam (Comedy) higher
  → Could boost Star Wars (Action) higher
  → Currently: treats all genres equally
```

### 3. Same Results For Everyone

**Problem:**
- Power user sees same results as new user
- Action fan sees same results as Romance fan
- Can't do "Because you liked..." suggestions

---

## How To Add Personalization

### Option 1: Re-rank Results

```python
# Current: Return ES results directly
return search_results

# Personalized: Re-rank based on user context
def personalize_results(search_results, user_context):
    for movie in search_results:
        score = movie.relevance_score
        
        # Boost if matches user's top genres
        for genre in movie.genres:
            if genre in user_context.top_genres:
                score *= 1.5  # 50% boost
        
        # Boost if similar to recent likes
        for liked_movie in user_context.recent_likes:
            if has_common_genres(movie, liked_movie):
                score *= 1.2  # 20% boost
        
        movie.personalized_score = score
    
    # Re-sort by personalized score
    return sorted(search_results, key=lambda x: x.personalized_score, reverse=True)
```

### Option 2: Modify ES Query

```python
# Add genre boosts to ES query
query_body = {
    "query": {
        "function_score": {
            "query": { ... },
            "functions": [
                # Boost user's favorite genres
                {
                    "filter": {"terms": {"genres": user_context.top_genres}},
                    "weight": 2.0
                }
            ]
        }
    }
}
```

### Option 3: Hybrid Approach

```python
# Step 1: ES gets 100 candidates (fast)
candidates = await elasticsearch.search(query, size=100)

# Step 2: Re-rank with user preferences (slower but only 100 items)
personalized = personalize_with_user_context(candidates, user_context)

# Step 3: Return top 10-20
return personalized[:10]
```

---

## Testing Current Behavior

### Test 1: Basic Search

```bash
curl "http://localhost:8000/api/v1/search?q=space+action&size=5"
```

**Expected:**
- "Last Action Hero" (has "action" in title)
- "Space Jam" (has "space" in title)
- "Lost in Space" (has both)

### Test 2: Genre Filter

```bash
curl "http://localhost:8000/api/v1/search?q=action&genres=Action&genres=Sci-Fi&size=10"
```

**Expected:**
- Only movies with Action OR Sci-Fi genres
- Still text-ranked by "action" match

### Test 3: Disable Boosts

```bash
curl "http://localhost:8000/api/v1/search?q=star&boost_popular=false&size=5"
```

**Expected:**
- Pure text relevance
- Obscure movies might rank higher

### Test 4: Same Results For All Users

```bash
# User 1
curl "http://localhost:8000/api/v1/search?q=romantic&size=5"

# User 42  
curl "http://localhost:8000/api/v1/search?q=romantic&size=5"

# Results should be IDENTICAL
```

---

## Summary

### Current State

| Feature | Status | Implementation |
|---------|--------|----------------|
| **Text search** | ✅ Working | Elasticsearch multi-match |
| **Typo tolerance** | ✅ Working | Fuzzy matching |
| **Genre filtering** | ✅ Working | Filter query |
| **Popularity boost** | ✅ Working | Function score |
| **Fast performance** | ✅ Working | < 50ms response |
| | | |
| **Personalization** | ❌ Missing | Not implemented |
| **User context** | ❌ Not used | Data exists, not integrated |
| **Collaborative filtering** | ❌ Missing | Not implemented |
| **Semantic search** | ❌ Missing | No embeddings |

### Key Points

1. **Search = Retrieval, NOT Recommendation**
   - Finds movies matching text query
   - Ranks by textual relevance
   - Same results for all users

2. **Designed For Speed**
   - Returns 50-200 candidates quickly
   - Later stages can add personalization
   - Good at RECALL, not PRECISION

3. **User Context Exists But Unused**
   - Built user profiles with top genres
   - Built recent likes tracking
   - **NOT integrated with search yet**

4. **Next Step: Personalization Layer**
   - Re-rank ES results using user context
   - Boost genres user likes
   - Filter based on user preferences
   - Add "Because you liked..." logic

**Bottom Line:** Current search is like Google (same for everyone). To make it Netflix-like (personalized), we need to add a re-ranking layer that uses the user context data.
