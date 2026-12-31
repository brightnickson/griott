"""
Search engine source adapter
"""
import httpx
from typing import Dict, Any, Optional
from app.sources.base_source import SearchSource, SearchResult, DiscoveredURL, SourceInfo
from app.discovery.schemas import SearchQuery
from app.sources.rate_limiter import rate_limiter
from app.core.config import settings


class SearchEngineSource(SearchSource):
    """Search engine source adapter (Google Custom Search API or similar)"""
    
    def __init__(self):
        super().__init__()
        self.name = "search_engine"
        self.source_type = "search_engine"
        self.description = "Search engine API for web discovery"
        self.is_enabled = True
        self.requires_api_key = bool(settings.GOOGLE_SEARCH_API_KEY)
        self.rate_limit = 10  # requests per second
        
        self.api_key = settings.GOOGLE_SEARCH_API_KEY
        self.search_engine_id = settings.GOOGLE_SEARCH_ENGINE_ID
        self.base_url = "https://www.googleapis.com/customsearch/v1"
    
    async def search(
        self,
        query: SearchQuery,
        filters: Optional[Dict[str, Any]] = None
    ) -> SearchResult:
        """Execute search using search engine API"""
        import time
        start_time = time.time()
        
        # Apply rate limiting
        await rate_limiter.acquire(self.name, self.rate_limit)
        
        urls = []
        error = None
        
        try:
            # Build search query string
            query_str = self.build_search_query(query)
            
            # Never substitute mock records for a real provider response.
            if not self.api_key or not self.search_engine_id:
                return SearchResult(
                    source_name=self.name,
                    urls=[],
                    total_results=0,
                    execution_time_ms=int((time.time() - start_time) * 1000),
                    error="Google Custom Search API key and search engine ID must be configured",
                )
            
            # Execute actual API search
            async with httpx.AsyncClient(timeout=30.0) as client:
                params = {
                    "key": self.api_key,
                    "cx": self.search_engine_id,
                    "q": query_str,
                    "num": min(query.target_count, 10),  # API limit per request
                }
                
                response = await client.get(self.base_url, params=params)
                response.raise_for_status()
                
                data = response.json()
                
                # Parse results
                if "items" in data:
                    for item in data["items"]:
                        urls.append(DiscoveredURL(
                            url=item.get("link", ""),
                            title=item.get("title", ""),
                            snippet=item.get("snippet", ""),
                            relevance_score=0.8,  # Default relevance
                        ))
        
        except httpx.HTTPStatusError as e:
            try:
                provider_message = e.response.json().get("error", {}).get("message")
            except (ValueError, AttributeError):
                provider_message = None
            error = f"Google Custom Search API returned HTTP {e.response.status_code}"
            if provider_message:
                error = f"{error}: {provider_message}"
        except httpx.HTTPError as e:
            error = f"Google Custom Search HTTP error: {type(e).__name__}"
        except Exception as e:
            error = f"Google Custom Search error: {type(e).__name__}"
        
        execution_time = int((time.time() - start_time) * 1000)
        
        return SearchResult(
            source_name=self.name,
            urls=urls,
            total_results=len(urls),
            execution_time_ms=execution_time,
            error=error,
        )
    
    async def health_check(self) -> bool:
        """Check if the search engine API is accessible"""
        if not self.api_key:
            return False
        
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                params = {
                    "key": self.api_key,
                    "cx": self.search_engine_id,
                    "q": "test",
                    "num": 1,
                }
                response = await client.get(self.base_url, params=params)
                return response.status_code == 200
        except Exception:
            return False
    
    def get_source_info(self) -> SourceInfo:
        """Return source information"""
        return SourceInfo(
            name=self.name,
            source_type=self.source_type,
            description=self.description,
            is_enabled=self.is_enabled,
            requires_api_key=self.requires_api_key,
            rate_limit=self.rate_limit,
            supported_filters=["industry", "country", "city", "keywords"],
        )
