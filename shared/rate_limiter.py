"""
Redis-based rate limiter
"""
import redis.asyncio as redis
from fastapi import HTTPException, Request
from typing import Optional
import logging

logger = logging.getLogger(__name__)


class RateLimiter:
    """Rate limiter using Redis for distributed rate limiting"""
    
    def __init__(self, redis_url: str = "redis://redis:6379"):
        self.redis_client: Optional[redis.Redis] = None
        self.redis_url = redis_url
    
    async def init(self):
        """Initialize Redis connection"""
        self.redis_client = await redis.from_url(
            self.redis_url,
            encoding="utf-8",
            decode_responses=True
        )
        logger.info("Rate limiter initialized with Redis")
    
    async def close(self):
        """Close Redis connection"""
        if self.redis_client:
            await self.redis_client.close()
    
    async def check_rate_limit(
        self,
        user_id: int,
        max_requests: int = 100,
        window_seconds: int = 60
    ) -> bool:
        """
        Check if user has exceeded rate limit
        
        Args:
            user_id: User identifier
            max_requests: Maximum requests allowed in window
            window_seconds: Time window in seconds
            
        Returns:
            True if within limits, raises HTTPException if exceeded
        """
        if not self.redis_client:
            logger.warning("Redis client not initialized, skipping rate limit")
            return True
        
        key = f"rate_limit:{user_id}"
        
        try:
            # Increment counter
            current = await self.redis_client.incr(key)
            
            # Set expiry on first request
            if current == 1:
                await self.redis_client.expire(key, window_seconds)
            
            # Check limit
            if current > max_requests:
                ttl = await self.redis_client.ttl(key)
                raise HTTPException(
                    status_code=429,
                    detail=f"Rate limit exceeded. Try again in {ttl} seconds",
                    headers={"Retry-After": str(ttl)}
                )
            
            return True
            
        except redis.RedisError as e:
            logger.error(f"Redis error in rate limiter: {e}")
            # Fail open - allow request if Redis is down
            return True
    
    async def get_remaining_requests(self, user_id: int, max_requests: int = 100) -> int:
        """Get remaining requests for user"""
        if not self.redis_client:
            return max_requests
        
        key = f"rate_limit:{user_id}"
        
        try:
            current = await self.redis_client.get(key)
            if current is None:
                return max_requests
            return max(0, max_requests - int(current))
        except redis.RedisError as e:
            logger.error(f"Redis error getting remaining requests: {e}")
            return max_requests


# Dependency for FastAPI
async def rate_limit_dependency(request: Request, rate_limiter: RateLimiter):
    """FastAPI dependency for rate limiting"""
    user_id = getattr(request.state, "user_id", None)
    
    if user_id:
        await rate_limiter.check_rate_limit(user_id)
    
    return True