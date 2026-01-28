"""
Movie search service using Elasticsearch.
Handles text-based movie retrieval with relevance ranking.
"""
from typing import List, Dict, Any, Optional
from app.core.elasticsearch import get_es_client
from app.core.config import get_settings

settings = get_settings()


class MovieSearchService:
    """
    Service for searching movies using Elasticsearch.
    
    This is a RETRIEVAL engine, not a recommender.
    Responsibilities:
    - Understand text queries
    - Rank by textual relevance
    - Be fast
    
    NOT responsible for:
    - Personalization
    - User embeddings
    - Heavy ML scoring
    """
    
    @staticmethod
    async def search_movies(
        query: str,
        genres: Optional[List[str]] = None,
        from_offset: int = 0,
        size: int = 100,
        min_score: float = 0.0
    ) -> Dict[str, Any]:
        """
        Search movies with multi-field query logic.
        
        Args:
            query: Search query string (e.g., "space action")
            genres: Optional list of genres to filter by
            from_offset: Starting position for pagination (default 0)
            size: Number of results to return (default 100 for candidate set)
            min_score: Minimum relevance score threshold
        
        Returns:
            Dictionary with 'results' (list of movies) and 'total' (total count)
        
        Query Strategy:
        - Title field: Heavy weight (boost=3.0)
        - Genres field: Light weight (boost=1.0)
        - Fuzzy matching enabled for typo tolerance
        """
        es = await get_es_client()
        
        # Build multi-match query
        must_queries = [
            {
                "multi_match": {
                    "query": query,
                    "fields": [
                        "title^3.0",  # Title heavily weighted
                        "title.raw^2.0",  # Raw title for exact matches
                        "genres"  # Genres lightly weighted
                    ],
                    "type": "best_fields",
                    "fuzziness": "AUTO",  # Typo tolerance
                    "operator": "or"
                }
            }
        ]
        
        # Add genre filter if provided
        filter_queries = []
        if genres:
            filter_queries.append({
                "terms": {"genres": genres}
            })
        
        # Build query body
        query_body = {
            "query": {
                "bool": {
                    "must": must_queries,
                    "filter": filter_queries
                }
            },
            "from": from_offset,
            "size": size,
            "min_score": min_score,
            "_source": [
                "movie_id", "title", "genres", "release_year",
                "popularity", "rating_count", "average_rating"
            ],
            "sort": [
                {"_score": {"order": "desc"}}
            ],
            "track_total_hits": True
        }
        
        # Execute search
        result = await es.search(
            index=settings.ELASTICSEARCH_INDEX,
            body=query_body
        )
        
        # Format results
        movies = []
        for hit in result['hits']['hits']:
            movie = hit['_source']
            movie['relevance_score'] = hit['_score']
            movies.append(movie)
        
        # Get total count
        total = result['hits']['total']['value']
        
        return {
            "results": movies,
            "total": total
        }
    
    @staticmethod
    async def search_with_boost(
        query: str,
        boost_popular: bool = True,
        boost_highly_rated: bool = True,
        genres: Optional[List[str]] = None,
        from_offset: int = 0,
        size: int = 100
    ) -> Dict[str, Any]:
        """
        Advanced search with optional popularity/rating boosts.
        
        Args:
            query: Search query string
            boost_popular: Boost popular movies (high rating count)
            boost_highly_rated: Boost highly-rated movies
            genres: Optional genre filters
            from_offset: Starting position for pagination (default 0)
            size: Number of results
        
        Returns:
            Dictionary with 'results' (list of movies) and 'total' (total count)
        """
        es = await get_es_client()
        
        # Build function score query
        functions = []
        
        if boost_popular:
            functions.append({
                "field_value_factor": {
                    "field": "popularity",
                    "factor": 0.5,
                    "modifier": "log1p",
                    "missing": 1  # Default to 1 instead of 0 to avoid zeroing out scores
                }
            })
        
        if boost_highly_rated:
            functions.append({
                "field_value_factor": {
                    "field": "average_rating",
                    "factor": 0.5,
                    "modifier": "none",
                    "missing": 0
                }
            })
        
        # Build must queries
        must_queries = [
            {
                "multi_match": {
                    "query": query,
                    "fields": ["title^3.0", "title.raw^2.0", "genres"],
                    "type": "best_fields",
                    "fuzziness": "AUTO"
                }
            }
        ]
        
        # Add genre filter
        filter_queries = []
        if genres:
            filter_queries.append({"terms": {"genres": genres}})
        
        # Build query body
        query_body = {
            "query": {
                "function_score": {
                    "query": {
                        "bool": {
                            "must": must_queries,
                            "filter": filter_queries
                        }
                    },
                    "functions": functions,
                    "score_mode": "sum",
                    "boost_mode": "sum"
                }
            },
            "from": from_offset,
            "size": size,
            "_source": [
                "movie_id", "title", "genres", "release_year",
                "popularity", "rating_count", "average_rating"
            ],
            "track_total_hits": True
        }
        
        # Execute search
        result = await es.search(
            index=settings.ELASTICSEARCH_INDEX,
            body=query_body
        )
        
        # Format results
        movies = []
        for hit in result['hits']['hits']:
            movie = hit['_source']
            movie['relevance_score'] = hit['_score']
            movies.append(movie)
        
        # Get total count
        total = result['hits']['total']['value']
        
        return {
            "results": movies,
            "total": total
        }
    
    @staticmethod
    async def get_movie_by_id(movie_id: int) -> Optional[Dict[str, Any]]:
        """
        Get a specific movie from Elasticsearch by ID.
        
        Args:
            movie_id: Movie ID
        
        Returns:
            Movie document or None if not found
        """
        es = await get_es_client()
        
        try:
            result = await es.get(
                index=settings.ELASTICSEARCH_INDEX,
                id=movie_id
            )
            return result['_source']
        except Exception:
            return None
