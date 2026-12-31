"""
Robots.txt Compliance Checker
"""
from urllib.robotparser import RobotFileParser
from urllib.parse import urlparse
from typing import Optional
import httpx


class RobotsChecker:
    """Check robots.txt compliance for crawling"""
    
    def __init__(self, user_agent: str = "*"):
        self.user_agent = user_agent
        self.cache = {}
    
    async def can_fetch(self, url: str, user_agent: str = None) -> bool:
        """
        Check if a URL can be fetched according to robots.txt
        
        Args:
            url: URL to check
            user_agent: User agent string (defaults to instance user_agent)
            
        Returns:
            True if allowed to fetch, False otherwise
        """
        if user_agent is None:
            user_agent = self.user_agent
        
        parsed = urlparse(url)
        robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
        
        # Check cache
        if robots_url in self.cache:
            rp = self.cache[robots_url]
        else:
            rp = await self._fetch_robots(robots_url)
            self.cache[robots_url] = rp
        
        if rp is None:
            # No robots.txt or error, allow by default
            return True
        
        return rp.can_fetch(user_agent, url)
    
    async def _fetch_robots(self, robots_url: str) -> Optional[RobotFileParser]:
        """
        Fetch and parse robots.txt
        
        Args:
            robots_url: URL of robots.txt
            
        Returns:
            RobotFileParser or None if fetch fails
        """
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.get(robots_url)
                if response.status_code == 200:
                    rp = RobotFileParser()
                    rp.parse(response.text.splitlines())
                    return rp
        except Exception:
            pass
        
        return None
    
    def clear_cache(self):
        """Clear the robots.txt cache"""
        self.cache.clear()
