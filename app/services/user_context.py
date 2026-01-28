"""
User context service - computes personalized user information from rating history.
"""
from typing import List, Optional, Dict
from collections import Counter
from sqlalchemy import select, func, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.models.movie import Movie
from app.models.rating import Rating
from app.schemas.user_context import UserContext, RecentLike


class UserContextService:
    """
    Service for computing user context from rating history.
    
    Analyzes user's ratings to determine:
    - Top genres (preferences)
    - Recent likes (4-5 star movies)
    - Activity level (rating frequency)
    - Rating patterns
    """
    
    @staticmethod
    async def get_user_context(
        session: AsyncSession,
        user_id: int
    ) -> Optional[UserContext]:
        """
        Compute comprehensive user context from rating history.
        
        Args:
            session: Database session
            user_id: User ID
        
        Returns:
            UserContext object or None if user not found
        """
        # Fetch user
        user_result = await session.execute(
            select(User).where(User.id == user_id)
        )
        user = user_result.scalar_one_or_none()
        if not user:
            return None
        
        # Get all user ratings with movie details
        ratings_query = select(
            Rating, Movie
        ).join(
            Movie, Rating.movie_id == Movie.id
        ).where(
            Rating.user_id == user_id
        ).order_by(
            desc(Rating.timestamp)
        )
        
        ratings_result = await session.execute(ratings_query)
        ratings_with_movies = ratings_result.all()
        
        if not ratings_with_movies:
            # User exists but has no ratings
            return UserContext(
                user_id=user.id,
                username=f"User #{user.id}",
                age=user.age,
                gender=user.gender,
                occupation=user.occupation,
                top_genres=[],
                recent_likes=[],
                activity_level="Low",
                total_ratings=0,
                average_rating=0.0,
                rating_distribution={1: 0, 2: 0, 3: 0, 4: 0, 5: 0}
            )
        
        # Compute statistics
        all_ratings = [rating.rating for rating, movie in ratings_with_movies]
        total_ratings = len(all_ratings)
        average_rating = sum(all_ratings) / total_ratings
        
        # Rating distribution
        rating_dist = Counter(all_ratings)
        rating_distribution = {
            1: rating_dist.get(1, 0),
            2: rating_dist.get(2, 0),
            3: rating_dist.get(3, 0),
            4: rating_dist.get(4, 0),
            5: rating_dist.get(5, 0)
        }
        
        # Activity level (based on total ratings)
        if total_ratings < 20:
            activity_level = "Low"
        elif total_ratings < 50:
            activity_level = "Medium"
        elif total_ratings < 100:
            activity_level = "High"
        else:
            activity_level = "Very High"
        
        # Top genres (from all rated movies)
        genre_scores: Dict[str, float] = {}
        for rating, movie in ratings_with_movies:
            if movie.genres:
                # Weight genres by rating (4-5 stars = positive, 1-2 stars = negative)
                weight = rating.rating - 3.0  # -2, -1, 0, 1, 2
                for genre in movie.genres:
                    genre_scores[genre] = genre_scores.get(genre, 0) + weight
        
        # Sort by score and take top 3
        top_genres = sorted(
            genre_scores.items(), 
            key=lambda x: x[1], 
            reverse=True
        )[:3]
        top_genres = [genre for genre, score in top_genres]
        
        # Recent likes (movies rated 4-5 stars, most recent first)
        recent_likes = []
        for rating, movie in ratings_with_movies:
            if rating.rating >= 4 and len(recent_likes) < 10:
                recent_likes.append(RecentLike(
                    movie_id=movie.id,
                    title=movie.title,
                    rating=rating.rating,
                    genres=movie.genres or []
                ))
        
        return UserContext(
            user_id=user.id,
            username=f"User #{user.id}",
            age=user.age,
            gender=user.gender,
            occupation=user.occupation,
            top_genres=top_genres,
            recent_likes=recent_likes,
            activity_level=activity_level,
            total_ratings=total_ratings,
            average_rating=round(average_rating, 2),
            rating_distribution=rating_distribution
        )
    
    @staticmethod
    async def get_batch_user_contexts(
        session: AsyncSession,
        user_ids: List[int]
    ) -> List[UserContext]:
        """
        Get contexts for multiple users efficiently.
        
        Args:
            session: Database session
            user_ids: List of user IDs
        
        Returns:
            List of UserContext objects
        """
        contexts = []
        for user_id in user_ids:
            context = await UserContextService.get_user_context(session, user_id)
            if context:
                contexts.append(context)
        return contexts
