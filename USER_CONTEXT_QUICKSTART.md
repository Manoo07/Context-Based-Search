# User Context API - Quick Reference

## 🎯 Endpoint

```
GET /api/v1/users/{user_id}/context
```

## 📥 Sample Request

```bash
curl http://localhost:8000/api/v1/users/42/context
```

## 📤 Sample Response

```json
{
  "user_id": 42,
  "username": "User #42",
  "age": 30,
  "gender": "M",
  "occupation": "administrator",
  "top_genres": ["Action", "Comedy", "Drama"],
  "recent_likes": [
    {
      "movie_id": 845,
      "title": "That Thing You Do! (1996)",
      "rating": 5,
      "genres": ["Comedy"]
    }
  ],
  "activity_level": "Very High",
  "total_ratings": 183,
  "average_rating": 3.73,
  "rating_distribution": {
    "1": 7,
    "2": 16,
    "3": 45,
    "4": 67,
    "5": 48
  }
}
```

## 🎨 UI Display Example

Based on your design:

```typescript
// USER CONTEXT Card
{
  avatar: "User #42",
  
  TOP GENRES: [
    "Action",    // Blue pill badge
    "Sci-Fi",    // Blue pill badge  
    "Thriller"   // Blue pill badge
  ],
  
  RECENT LIKES: [
    "• Terminator 2",
    "• Aliens", 
    "• Blade Runner"
  ],
  
  ACTIVITY: "High"  // Green badge
}
```

## 🔥 Test Users

| User ID | Activity | Top Genres | Avg Rating |
|---------|----------|------------|------------|
| 1 | Very High | Drama, Comedy, Sci-Fi | 3.61 |
| 42 | Very High | Action, Comedy, Drama | 3.73 |
| 13 | Very High | Drama, Romance, War | 3.10 |
| 100 | High | Thriller, Drama, Action | 3.07 |
| 200 | Very High | Action, Drama, Adventure | 4.03 |

## ⚡ Quick Test

```bash
# Test generation
python scripts/test_user_context.py

# Test API (requires server running)
curl http://localhost:8000/api/v1/users/42/context | jq .

# Start server
uvicorn app.main:app --reload

# View docs
open http://localhost:8000/docs
```

## 🎯 What You Built

✅ Personalized user profiles from rating history
✅ Top 3 favorite genres (weighted by ratings)
✅ Recent 4-5 star movies
✅ Activity level calculation
✅ In-memory cache (5-minute TTL)
✅ REST API with Swagger docs
✅ **Ready for UI integration!**

## 📚 Full Documentation

See `USER_CONTEXT.md` for complete details.
