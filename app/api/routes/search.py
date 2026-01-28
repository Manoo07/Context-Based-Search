"""
Search API endpoints for movie retrieval using Elasticsearch.
"""
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Query, HTTPException, Depends
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from app.search.service import MovieSearchService
from app.services.reranker import RuleBasedReranker
from app.services.user_context import UserContextService
from app.core.database import get_db
from app.crud import user as user_crud

router = APIRouter(prefix="/search", tags=["search"])


class MovieSearchResult(BaseModel):
    """Schema for search result movie."""
    movie_id: int = Field(..., description="Movie database ID")
    title: str = Field(..., description="Movie title with year")
    genres: List[str] = Field(default_factory=list, description="List of genres")
    release_year: Optional[int] = Field(None, description="Release year")
    popularity: float = Field(..., description="Popularity score (normalized rating count)")
    rating_count: int = Field(..., description="Total number of ratings")
    average_rating: float = Field(..., description="Average rating (1-5 stars)")
    relevance_score: float = Field(..., description="Elasticsearch relevance score")


class SearchResponse(BaseModel):
    """Schema for search API response."""
    query: str = Field(..., description="Original search query")
    total: int = Field(..., description="Total number of results found")
    page: int = Field(..., description="Current page number (1-indexed)")
    page_size: int = Field(..., description="Number of results per page")
    total_pages: int = Field(..., description="Total number of pages")
    results: List[MovieSearchResult] = Field(..., description="List of matching movies")
    is_personalized: bool = Field(default=False, description="Whether results are personalized")
    message: str = Field(default="", description="Additional information about search")


class PersonalizedSearchResult(BaseModel):
    """Schema for personalized search result with signal breakdown."""
    movie: MovieSearchResult = Field(..., description="Movie details")
    final_score: float = Field(..., description="Final personalized score (0-1)")
    original_score: float = Field(..., description="Original Elasticsearch score")
    signals: Optional[Dict[str, float]] = Field(None, description="Individual signal scores")
    signal_weights: Optional[Dict[str, float]] = Field(None, description="Weight of each signal")
    explanation: Optional[str] = Field(None, description="Human-readable explanation")


class PersonalizedSearchResponse(BaseModel):
    """Schema for personalized search response."""
    query: str = Field(..., description="Original search query")
    user_id: int = Field(..., description="User ID for personalization")
    total: int = Field(..., description="Total number of results")
    page: int = Field(..., description="Current page number (1-indexed)")
    page_size: int = Field(..., description="Number of results per page")
    total_pages: int = Field(..., description="Total number of pages")
    results: List[PersonalizedSearchResult] = Field(..., description="Personalized results")
    is_personalized: bool = Field(default=True, description="Always true for this endpoint")
    message: str = Field(default="", description="Additional information")


class ComparisonResponse(BaseModel):
    """Schema for comparison between unpersonalized and personalized results."""
    query: str = Field(..., description="Search query")
    user_id: int = Field(..., description="User ID for personalization")
    user_context: Dict[str, Any] = Field(..., description="User's context (top genres, etc.)")
    unpersonalized: List[MovieSearchResult] = Field(..., description="Standard search results")
    personalized: List[PersonalizedSearchResult] = Field(..., description="Re-ranked results")
    comparison_summary: Dict[str, Any] = Field(..., description="Summary of differences")


@router.get(
    "",
    response_model=SearchResponse,
    summary="Search movies",
    description="""
    **Text-based movie search using Elasticsearch.**
    
    This endpoint performs **unpersonalized** search based on textual relevance.
    
    ### How It Works
    
    **Search Strategy:**
    - Title field is heavily weighted (3x boost)
    - Genres are lightly weighted
    - Fuzzy matching enabled for typo tolerance
    - Returns candidate set of up to 200 movies
    
    **What This Is NOT:**
    - ❌ Not personalized recommendations
    - ❌ Not using user embeddings
    - ❌ Not doing collaborative filtering
    
    **What This IS:**
    - ✅ Fast text-based retrieval
    - ✅ Relevance-ranked results
    - ✅ Genre filtering support
    - ✅ Candidate generation for re-ranking
    
    ### Example Queries
    
    - `?q=space action` - Find space-themed action movies
    - `?q=toy story` - Find Toy Story movies
    - `?q=romantic comedy&genres=Romance,Comedy` - Filter by genres
    - `?q=star wars&size=10` - Limit to top 10 results
    
    ### Candidate Set Size
    
    By default, returns up to 50 results (not 10).
    - Elasticsearch is good at **recall** (finding relevant items)
    - Re-rankers are good at **precision** (ordering them perfectly)
    - Later stages can re-rank these 50 to personalized top 10
    
    ### Response
    
    Each movie includes:
    - Relevance score (text matching quality)
    - Popularity metrics (rating count)
    - Average rating
    - Genres and metadata
    """,
    responses={
        200: {
            "description": "Search results returned successfully",
            "content": {
                "application/json": {
                    "example": {
                        "query": "space action",
                        "total": 15,
                        "results": [
                            {
                                "movie_id": 50,
                                "title": "Star Wars (1977)",
                                "genres": ["Action", "Adventure", "Sci-Fi"],
                                "release_year": 1977,
                                "popularity": 5.83,
                                "rating_count": 583,
                                "average_rating": 4.36,
                                "relevance_score": 15.42
                            }
                        ],
                        "is_personalized": False,
                        "message": "These are unpersonalized search results based on text relevance."
                    }
                }
            }
        },
        400: {"description": "Invalid query parameters"},
        500: {"description": "Search service error"}
    }
)
async def search_movies(
    q: str = Query(
        ...,
        min_length=1,
        max_length=200,
        description="Search query (e.g., 'space action', 'romantic comedy')",
        example="space action"
    ),
    genres: Optional[List[str]] = Query(
        None,
        description="Filter by genres (can specify multiple)",
        example=["Action", "Sci-Fi"]
    ),
    page: int = Query(
        1,
        ge=1,
        description="Page number (1-indexed)",
        example=1
    ),
    size: int = Query(
        20,
        ge=1,
        le=100,
        description="Number of results per page (1-100, default 20)",
        example=20
    ),
    boost_popular: bool = Query(
        True,
        description="Boost popular movies (with many ratings)"
    ),
    boost_highly_rated: bool = Query(
        False,
        description="Boost highly-rated movies"
    )
):
    """
    Search for movies using text query with optional filters.
    
    **Note:** These are unpersonalized search results based purely on text relevance.
    """
    try:
        # Calculate offset for pagination
        from_offset = (page - 1) * size
        
        # Execute search with pagination
        if boost_popular or boost_highly_rated:
            search_result = await MovieSearchService.search_with_boost(
                query=q,
                genres=genres,
                from_offset=from_offset,
                size=size,
                boost_popular=boost_popular,
                boost_highly_rated=boost_highly_rated
            )
        else:
            search_result = await MovieSearchService.search_movies(
                query=q,
                genres=genres,
                from_offset=from_offset,
                size=size
            )
        
        # Extract results and total count
        results = search_result["results"]
        total = search_result["total"]
        total_pages = (total + size - 1) // size  # Ceiling division
        
        # Format response
        return SearchResponse(
            query=q,
            total=total,
            page=page,
            page_size=size,
            total_pages=total_pages,
            results=[MovieSearchResult(**movie) for movie in results],
            is_personalized=False,
            message="These are unpersonalized search results based on text relevance."
        )
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Search failed: {str(e)}"
        )


@router.get(
    "/suggest",
    summary="Get search suggestions",
    description="""
    **Auto-complete suggestions for search queries.**
    
    Returns movie titles that match the partial query.
    Useful for implementing search-as-you-type functionality.
    """
)
async def search_suggestions(
    q: str = Query(
        ...,
        min_length=2,
        max_length=100,
        description="Partial search query",
        example="star"
    ),
    size: int = Query(
        5,
        ge=1,
        le=20,
        description="Number of suggestions to return"
    )
):
    """Get auto-complete suggestions."""
    try:
        # Use prefix search for suggestions
        results = await MovieSearchService.search_movies(
            query=q,
            size=size
        )
        
        # Return just titles
        suggestions = [
            {"movie_id": movie["movie_id"], "title": movie["title"]}
            for movie in results
        ]
        
        return {
            "query": q,
            "suggestions": suggestions
        }
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Suggestions failed: {str(e)}"
        )


@router.get(
    "/personalized",
    response_model=PersonalizedSearchResponse,
    summary="Personalized movie search",
    description="""
    **Personalized search using rule-based re-ranking.**
    
    This endpoint:
    1. Retrieves candidate movies from Elasticsearch (text relevance)
    2. Fetches user context (top genres, recent likes, preferences)
    3. Re-ranks results using four signals with weighted combination
    
    ### Re-Ranking Signals
    
    **Formula:** `final_score = 0.5×ES + 0.3×Genre + 0.1×Recent + 0.1×Popularity`
    
    1. **ES Relevance (50% weight):** How well the movie matches your search query
    2. **Genre Match (30% weight):** Overlap with your favorite genres
    3. **Recent Similarity (10% weight):** Similarity to movies you recently liked
    4. **Popularity (10% weight):** Movie popularity (logarithmic scale)
    
    ### Example
    
    User who loves Action/Comedy searching "space":
    - Movies with Action/Comedy genres get boosted
    - Movies similar to recent 4-5 star ratings get small boost
    - Popular movies get small boost
    - Final ranking balances all factors
    
    ### Response
    
    Each result includes:
    - Movie details with personalized score
    - Individual signal values (for explainability)
    - Signal weights used
    - Optional explanation of why movie was ranked
    """,
    responses={
        200: {"description": "Personalized results returned successfully"},
        404: {"description": "User not found"},
        500: {"description": "Search or re-ranking failed"}
    }
)
async def personalized_search(
    user_id: int = Query(..., description="User ID for personalization", example=42),
    q: str = Query(
        ...,
        min_length=1,
        max_length=200,
        description="Search query",
        example="space action"
    ),
    page: int = Query(
        1,
        ge=1,
        description="Page number (1-indexed)",
        example=1
    ),
    size: int = Query(
        10,
        ge=1,
        le=50,
        description="Number of results per page (after re-ranking)"
    ),
    candidate_size: int = Query(
        200,
        ge=10,
        le=500,
        description="Number of candidates to fetch from Elasticsearch for re-ranking"
    ),
    include_explanation: bool = Query(
        True,
        description="Include human-readable explanation for each result"
    ),
    db: AsyncSession = Depends(get_db)
):
    """
    Search with personalization based on user preferences.
    
    Fetches more candidates than needed, re-ranks them using user context,
    and returns top N personalized results.
    """
    try:
        # 1. Verify user exists
        user = await user_crud.get_user_by_id(db, user_id)
        if not user:
            raise HTTPException(status_code=404, detail=f"User {user_id} not found")
        
        # 2. Get unpersonalized search results (larger candidate set)
        search_result = await MovieSearchService.search_with_boost(
            query=q,
            from_offset=0,
            size=candidate_size,
            boost_popular=True,
            boost_highly_rated=False
        )
        
        search_results = search_result["results"]
        total_candidates = search_result["total"]
        
        if not search_results:
            return PersonalizedSearchResponse(
                query=q,
                user_id=user_id,
                total=0,
                page=page,
                page_size=size,
                total_pages=0,
                results=[],
                is_personalized=True,
                message="No movies found matching your query"
            )
        
        # 3. Get user context
        user_context = await UserContextService.get_user_context(db, user_id)
        
        # 4. Re-rank using rule-based reranker
        reranker = RuleBasedReranker()
        
        # Format search results for reranker
        formatted_results = [
            {
                "movie": result,
                "score": result["relevance_score"]
            }
            for result in search_results
        ]
        
        reranked = reranker.rerank(
            search_results=formatted_results,
            user_context=user_context,
            include_signals=True
        )
        
        # 5. Apply pagination to reranked results
        start_idx = (page - 1) * size
        end_idx = start_idx + size
        paginated_results = reranked[start_idx:end_idx]
        
        # Calculate pagination metadata
        total_reranked = len(reranked)
        total_pages = (total_reranked + size - 1) // size  # Ceiling division
        
        # 6. Format response with explanations
        personalized_results = []
        for result in paginated_results:
            movie_result = MovieSearchResult(**result['movie'])
            
            personalized_result = PersonalizedSearchResult(
                movie=movie_result,
                final_score=result['final_score'],
                original_score=result['original_score'],
                signals=result.get('signals'),
                signal_weights=result.get('signal_weights'),
                explanation=reranker.explain_score(result) if include_explanation else None
            )
            personalized_results.append(personalized_result)
        
        return PersonalizedSearchResponse(
            query=q,
            user_id=user_id,
            total=total_reranked,
            page=page,
            page_size=size,
            total_pages=total_pages,
            results=personalized_results,
            is_personalized=True,
            message=f"Results personalized for user {user_id} based on top genres: {', '.join(user_context.top_genres[:3])}"
        )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Personalized search failed: {str(e)}"
        )


@router.get(
    "/compare",
    response_model=ComparisonResponse,
    summary="Compare unpersonalized vs personalized search",
    description="""
    **Side-by-side comparison of search approaches.**
    
    This endpoint is useful for:
    - Demos showing personalization impact
    - A/B testing different ranking approaches
    - Understanding how user context affects results
    
    ### What It Returns
    
    1. **Unpersonalized Results:** Standard Elasticsearch text relevance
    2. **Personalized Results:** Re-ranked using user context signals
    3. **User Context:** Shows what preferences drove the personalization
    4. **Comparison Summary:** Highlights key differences
    
    ### Example Use Case
    
    Show two users with different preferences searching "space":
    - User #42 (loves Action): Gets action-heavy results
    - User #13 (loves Drama): Gets drama-heavy results
    
    Same query, different personalized rankings!
    """,
    responses={
        200: {"description": "Comparison results returned successfully"},
        404: {"description": "User not found"},
        500: {"description": "Comparison failed"}
    }
)
async def compare_search(
    user_id: int = Query(..., description="User ID for personalization", example=42),
    q: str = Query(
        ...,
        min_length=1,
        max_length=200,
        description="Search query",
        example="space action"
    ),
    size: int = Query(
        10,
        ge=1,
        le=50,
        description="Number of results to return for each approach"
    ),
    candidate_size: int = Query(
        100,
        ge=10,
        le=200,
        description="Number of candidates for re-ranking"
    ),
    db: AsyncSession = Depends(get_db)
):
    """
    Compare unpersonalized and personalized search results side-by-side.
    
    Useful for demos and understanding personalization impact.
    """
    try:
        # 1. Verify user exists
        user = await user_crud.get_user_by_id(db, user_id)
        if not user:
            raise HTTPException(status_code=404, detail=f"User {user_id} not found")
        
        # 2. Get unpersonalized results
        search_result = await MovieSearchService.search_with_boost(
            query=q,
            from_offset=0,
            size=candidate_size,
            boost_popular=True,
            boost_highly_rated=False
        )
        
        unpersonalized_results = search_result["results"]
        
        if not unpersonalized_results:
            return ComparisonResponse(
                query=q,
                user_id=user_id,
                user_context={},
                unpersonalized=[],
                personalized=[],
                comparison_summary={
                    "message": "No movies found matching your query"
                }
            )
        
        # 3. Get user context
        user_context = await UserContextService.get_user_context(db, user_id)
        
        # 4. Re-rank using rule-based reranker
        reranker = RuleBasedReranker()
        
        # Format search results for reranker
        formatted_results = [
            {
                "movie": result,
                "score": result["relevance_score"]
            }
            for result in unpersonalized_results
        ]
        
        reranked = reranker.rerank(
            search_results=formatted_results,
            user_context=user_context,
            include_signals=True
        )
        
        # 5. Take top N from each
        top_unpersonalized = [MovieSearchResult(**r) for r in unpersonalized_results[:size]]
        top_reranked = reranked[:size]
        
        # Format personalized results
        personalized_results = []
        for result in top_reranked:
            movie_result = MovieSearchResult(**result['movie'])
            personalized_result = PersonalizedSearchResult(
                movie=movie_result,
                final_score=result['final_score'],
                original_score=result['original_score'],
                signals=result.get('signals'),
                signal_weights=result.get('signal_weights'),
                explanation=reranker.explain_score(result)
            )
            personalized_results.append(personalized_result)
        
        # 6. Build comparison summary
        unpersonalized_titles = [r.title for r in top_unpersonalized]
        personalized_titles = [r.movie.title for r in personalized_results]
        
        # Find movies that moved up/down significantly
        position_changes = []
        for i, p_result in enumerate(personalized_results):
            p_title = p_result.movie.title
            if p_title in unpersonalized_titles:
                old_pos = unpersonalized_titles.index(p_title)
                new_pos = i
                if abs(old_pos - new_pos) > 2:  # Significant movement
                    position_changes.append({
                        "title": p_title,
                        "old_position": old_pos + 1,
                        "new_position": new_pos + 1,
                        "change": old_pos - new_pos,
                        "reason": "genre match" if p_result.signals and p_result.signals.get('genre_match', 0) > 0.5 else "relevance"
                    })
        
        comparison_summary = {
            "user_top_genres": user_context.top_genres[:3],
            "significant_position_changes": position_changes[:5],
            "avg_genre_match_score": sum(r.signals.get('genre_match', 0) for r in personalized_results if r.signals) / len(personalized_results) if personalized_results else 0,
            "message": f"Personalization boosted movies matching user's preferences: {', '.join(user_context.top_genres[:3])}"
        }
        
        # Format user context for response
        user_context_dict = {
            "user_id": user_context.user_id,
            "username": user_context.username,
            "top_genres": user_context.top_genres,
            "activity_level": user_context.activity_level,
            "total_ratings": user_context.total_ratings,
            "average_rating": user_context.average_rating,
            "recent_likes_count": len(user_context.recent_likes) if user_context.recent_likes else 0
        }
        
        return ComparisonResponse(
            query=q,
            user_id=user_id,
            user_context=user_context_dict,
            unpersonalized=top_unpersonalized,
            personalized=personalized_results,
            comparison_summary=comparison_summary
        )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Comparison failed: {str(e)}"
        )

