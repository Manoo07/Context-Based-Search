"""
Simple in-memory cache for user contexts.
"""
from typing import Dict, Optional
from datetime import datetime, timedelta
from app.schemas.user_context import UserContext


class UserContextCache:
    """
    In-memory cache for user contexts with TTL.
    
    In production, use Redis or Memcached.
    For demo purposes, simple dict cache is sufficient.
    """
    
    def __init__(self, ttl_seconds: int = 300):
        """
        Initialize cache.
        
        Args:
            ttl_seconds: Time-to-live in seconds (default 5 minutes)
        """
        self._cache: Dict[int, tuple[UserContext, datetime]] = {}
        self._ttl = timedelta(seconds=ttl_seconds)
    
    def get(self, user_id: int) -> Optional[UserContext]:
        """
        Get cached user context if available and not expired.
        
        Args:
            user_id: User ID
        
        Returns:
            UserContext or None if not cached or expired
        """
        if user_id in self._cache:
            context, timestamp = self._cache[user_id]
            if datetime.now() - timestamp < self._ttl:
                return context
            else:
                # Expired, remove from cache
                del self._cache[user_id]
        return None
    
    def set(self, user_id: int, context: UserContext):
        """
        Cache user context.
        
        Args:
            user_id: User ID
            context: UserContext to cache
        """
        self._cache[user_id] = (context, datetime.now())
    
    def invalidate(self, user_id: int):
        """
        Remove user from cache.
        
        Args:
            user_id: User ID to invalidate
        """
        if user_id in self._cache:
            del self._cache[user_id]
    
    def clear(self):
        """Clear entire cache."""
        self._cache.clear()
    
    def size(self) -> int:
        """Get cache size."""
        return len(self._cache)


# Global cache instance
user_context_cache = UserContextCache(ttl_seconds=300)
