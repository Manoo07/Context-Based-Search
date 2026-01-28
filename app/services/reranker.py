"""
Rule-based re-ranking service for personalizing search results.

This service takes unpersonalized Elasticsearch results and re-ranks them
using user context signals:
- ES Relevance (0.5 weight): Normalized Elasticsearch score
- Genre Match (0.3 weight): Overlap between movie genres and user's top genres
- Recent Similarity (0.1 weight): Similarity to user's recent likes
- Popularity (0.1 weight): Movie popularity based on rating count
"""

import math
from typing import List, Dict, Set, Tuple
from app.schemas.user_context import UserContext
from app.schemas.movie import Movie


class RuleBasedReranker:
    """Re-ranks search results using rule-based personalization signals."""
    
    # Signal weights (must sum to 1.0)
    WEIGHT_ES = 0.5
    WEIGHT_GENRE = 0.3
    WEIGHT_RECENT = 0.1
    WEIGHT_POPULARITY = 0.1
    
    def __init__(self):
        """Initialize the reranker."""
        pass
    
    def rerank(
        self,
        search_results: List[Dict],
        user_context: UserContext,
        include_signals: bool = True
    ) -> List[Dict]:
        """
        Re-rank search results using user context.
        
        Args:
            search_results: List of movies from Elasticsearch with scores
            user_context: User's context (top genres, recent likes, etc.)
            include_signals: Whether to include signal breakdown in results
            
        Returns:
            Re-ranked list of movies with personalized scores and optional signal breakdown
        """
        if not search_results:
            return []
        
        # Extract user's preferred genres and recent liked genres
        user_top_genres = set(user_context.top_genres) if user_context.top_genres else set()
        recent_liked_genres = self._extract_recent_liked_genres(user_context)
        
        # Normalize ES scores (min-max normalization)
        es_scores = [result.get('score', 0.0) for result in search_results]
        max_es_score = max(es_scores) if es_scores else 1.0
        min_es_score = min(es_scores) if es_scores else 0.0
        es_range = max_es_score - min_es_score if max_es_score > min_es_score else 1.0
        
        # Compute signals and final scores for each result
        reranked = []
        for result in search_results:
            movie = result.get('movie', {})
            es_score = result.get('score', 0.0)
            
            # Compute individual signals
            s_es = self._normalize_es_score(es_score, min_es_score, es_range)
            s_genre = self._compute_genre_match(movie.get('genres', []), user_top_genres)
            s_recent = self._compute_recent_similarity(movie.get('genres', []), recent_liked_genres)
            s_popularity = self._compute_popularity_score(movie.get('rating_count', 0))
            
            # Compute final weighted score
            final_score = (
                self.WEIGHT_ES * s_es +
                self.WEIGHT_GENRE * s_genre +
                self.WEIGHT_RECENT * s_recent +
                self.WEIGHT_POPULARITY * s_popularity
            )
            
            # Build result with signals
            reranked_result = {
                'movie': movie,
                'original_score': es_score,
                'final_score': final_score
            }
            
            if include_signals:
                reranked_result['signals'] = {
                    'es_relevance': round(s_es, 3),
                    'genre_match': round(s_genre, 3),
                    'recent_similarity': round(s_recent, 3),
                    'popularity': round(s_popularity, 3)
                }
                reranked_result['signal_weights'] = {
                    'es_relevance': self.WEIGHT_ES,
                    'genre_match': self.WEIGHT_GENRE,
                    'recent_similarity': self.WEIGHT_RECENT,
                    'popularity': self.WEIGHT_POPULARITY
                }
            
            reranked.append(reranked_result)
        
        # Sort by final score (descending)
        reranked.sort(key=lambda x: x['final_score'], reverse=True)
        
        return reranked
    
    def _normalize_es_score(self, score: float, min_score: float, score_range: float) -> float:
        """
        Normalize Elasticsearch score to [0, 1] range using min-max normalization.
        
        Args:
            score: Raw Elasticsearch score
            min_score: Minimum score in the result set
            score_range: Range of scores (max - min)
            
        Returns:
            Normalized score in [0, 1] range
        """
        if score_range == 0:
            return 1.0
        return (score - min_score) / score_range
    
    def _compute_genre_match(self, movie_genres: List[str], user_top_genres: Set[str]) -> float:
        """
        Compute genre match score based on overlap with user's top genres.
        
        Args:
            movie_genres: List of genres for the movie
            user_top_genres: Set of user's top preferred genres
            
        Returns:
            Genre match score in [0, 1] range
        """
        if not user_top_genres or not movie_genres:
            return 0.0
        
        # Calculate overlap
        movie_genre_set = set(movie_genres)
        overlap = movie_genre_set.intersection(user_top_genres)
        
        # Score = overlap / user's top genres count
        # This gives higher score when more of user's preferred genres are present
        return len(overlap) / len(user_top_genres)
    
    def _compute_recent_similarity(self, movie_genres: List[str], recent_liked_genres: Set[str]) -> float:
        """
        Compute similarity to recently liked movies based on genre overlap.
        
        Args:
            movie_genres: List of genres for the movie
            recent_liked_genres: Set of genres from user's recent likes
            
        Returns:
            Recent similarity score in [0, 1] range
        """
        if not recent_liked_genres or not movie_genres:
            return 0.0
        
        # Calculate overlap with recent likes
        movie_genre_set = set(movie_genres)
        overlap = movie_genre_set.intersection(recent_liked_genres)
        
        # Return 1.0 if any overlap, 0.0 otherwise (simple boolean signal)
        # Could be made more sophisticated with weighted overlap
        return 1.0 if overlap else 0.0
    
    def _compute_popularity_score(self, rating_count: int) -> float:
        """
        Compute popularity score using logarithmic scaling.
        
        Args:
            rating_count: Number of ratings the movie has received
            
        Returns:
            Popularity score in [0, 1] range (approximately)
        """
        if rating_count <= 0:
            return 0.0
        
        # Use log scale to handle wide range of rating counts
        # log(100) ≈ 4.6, so we normalize by dividing by 5 to get approximate [0, 1] range
        # Movies with 100+ ratings will score ~0.9+
        log_count = math.log(rating_count + 1)  # +1 to handle log(0)
        return min(log_count / 5.0, 1.0)
    
    def _extract_recent_liked_genres(self, user_context: UserContext) -> Set[str]:
        """
        Extract unique genres from user's recent likes.
        
        Args:
            user_context: User's context with recent likes
            
        Returns:
            Set of genres from recently liked movies
        """
        genres = set()
        if user_context.recent_likes:
            for like in user_context.recent_likes:
                if like.genres:
                    genres.update(like.genres)
        return genres
    
    def explain_score(self, result: Dict) -> str:
        """
        Generate a human-readable explanation of why a movie was ranked.
        
        Args:
            result: Re-ranked result with signals
            
        Returns:
            Explanation string
        """
        if 'signals' not in result:
            return "No signal information available"
        
        signals = result['signals']
        movie_title = result['movie'].get('title', 'Unknown')
        
        explanations = []
        
        # ES relevance
        if signals['es_relevance'] > 0.7:
            explanations.append(f"highly relevant to your search query (score: {signals['es_relevance']:.2f})")
        elif signals['es_relevance'] > 0.4:
            explanations.append(f"moderately relevant to your search (score: {signals['es_relevance']:.2f})")
        
        # Genre match
        if signals['genre_match'] > 0.5:
            explanations.append(f"matches {int(signals['genre_match'] * 100)}% of your favorite genres")
        
        # Recent similarity
        if signals['recent_similarity'] > 0:
            explanations.append("similar to movies you recently liked")
        
        # Popularity
        if signals['popularity'] > 0.6:
            explanations.append("popular among users")
        
        if explanations:
            return f"'{movie_title}' ranked high because it is " + ", ".join(explanations) + "."
        else:
            return f"'{movie_title}' matched your search query."
