"""
Rate limiter for source adapters
"""
import time
import asyncio
from typing import Dict
from collections import defaultdict
from app.core.config import settings


class RateLimiter:
    """Token bucket rate limiter for source requests"""
    
    def __init__(self):
        self.tokens: Dict[str, float] = defaultdict(float)
        self.last_update: Dict[str, float] = defaultdict(float)
        self.lock = asyncio.Lock()
    
    async def acquire(self, source_name: str, rate_limit: int = 10) -> None:
        """
        Acquire a token from the rate limiter
        
        Args:
            source_name: Name of the source
            rate_limit: Requests per second
        """
        async with self.lock:
            now = time.time()
            
            # Initialize if first request
            if source_name not in self.last_update:
                self.last_update[source_name] = now
                self.tokens[source_name] = rate_limit
            
            # Calculate time elapsed and refill tokens
            elapsed = now - self.last_update[source_name]
            self.tokens[source_name] += elapsed * rate_limit
            self.tokens[source_name] = min(self.tokens[source_name], rate_limit)
            self.last_update[source_name] = now
            
            # Wait if no tokens available
            if self.tokens[source_name] < 1:
                wait_time = (1 - self.tokens[source_name]) / rate_limit
                await asyncio.sleep(wait_time)
                self.tokens[source_name] = 0
            else:
                self.tokens[source_name] -= 1
    
    async def acquire_with_timeout(
        self,
        source_name: str,
        rate_limit: int = 10,
        timeout: float = 30.0
    ) -> bool:
        """
        Acquire a token with timeout
        
        Args:
            source_name: Name of the source
            rate_limit: Requests per second
            timeout: Maximum time to wait
            
        Returns:
            True if token acquired, False if timeout
        """
        try:
            await asyncio.wait_for(
                self.acquire(source_name, rate_limit),
                timeout=timeout
            )
            return True
        except asyncio.TimeoutError:
            return False


# Global rate limiter instance
rate_limiter = RateLimiter()
