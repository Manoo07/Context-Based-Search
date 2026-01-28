# Elasticsearch Search - Quick Start

## 🚀 Quick Commands

### Start Services
```bash
# Start Elasticsearch
docker-compose up -d elasticsearch

# Verify ES is running
curl http://localhost:9200/_cluster/health
```

### Index Movies
```bash
cd /Users/mboinapally/Developer/OSI\ Digital/Context\ Search/Backend
source venv/bin/activate
python scripts/index_movies.py
```

### Test Search
```bash
python scripts/test_search.py
```

### Start API Server
```bash
uvicorn app.main:app --reload
```

## 📡 API Endpoints

### Search Movies
```bash
# Basic search
curl "http://localhost:8000/api/v1/search?q=space+action&size=10"

# With genre filter
curl "http://localhost:8000/api/v1/search?q=action&genres=Action&size=10"

# With boosts
curl "http://localhost:8000/api/v1/search?q=comedy&boost_popular=true&size=10"
```

### Get Suggestions
```bash
curl "http://localhost:8000/api/v1/search/suggest?q=star&size=5"
```

## 🔍 Example Queries

| Query | What It Tests |
|-------|--------------|
| `?q=toy story` | Exact title match |
| `?q=space action` | Multi-word search |
| `?q=romantic&genres=Romance` | Genre filtering |
| `?q=star&boost_popular=true` | Popularity boost |
| `?q=horror&genres=Horror` | Combined search + filter |

## 📊 Access Points

- **API Docs:** http://localhost:8000/docs
- **Elasticsearch:** http://localhost:9200
- **Adminer (DB UI):** http://localhost:8080

## ✅ Quick Health Check

```bash
# Check all services
docker-compose ps

# ES health
curl http://localhost:9200/_cluster/health?pretty

# Index stats
curl http://localhost:9200/movies/_count?pretty

# API health
curl http://localhost:8000/api/v1/health
```

## 🎯 What You Built

✅ Elasticsearch 8.11 in Docker
✅ 1,682 movies indexed
✅ Fast text-based search
✅ Genre filtering
✅ Popularity/rating boosts
✅ Candidate set generation (50-200 results)
✅ FastAPI endpoints with Swagger
✅ **Unpersonalized** search results

## 📝 Key Points

1. **This is a RETRIEVAL engine**, not a recommender
2. Results are **NOT personalized** (same for all users)
3. Elasticsearch is good at **RECALL** (finding relevant items)
4. Returns **50-200 candidates** for later re-ranking
5. Re-rankers will handle **PRECISION** (perfect ordering)

## 🔄 Next Steps

- [ ] Add re-ranking layer (collaborative filtering)
- [ ] Implement personalization (user preferences)
- [ ] Add vector embeddings (semantic search)
- [ ] Build recommendation algorithms
- [ ] Add analytics (track searches, clicks)

## 📚 Full Documentation

See `SEARCH_ENGINE.md` for complete documentation.
