"""Business directory source adapter."""
from typing import Dict, Any, Optional
from app.sources.base_source import SearchSource, SearchResult, DiscoveredURL, SourceInfo
from app.discovery.schemas import SearchQuery
from app.sources.rate_limiter import rate_limiter


class DirectorySource(SearchSource):
    """Business directory source adapter"""
    
    def __init__(self):
        super().__init__()
        self.name = "directory"
        self.source_type = "directory"
        self.description = "Business directory for company listings"
        self.is_enabled = False
        self.requires_api_key = False
        self.rate_limit = 5
    
    async def search(
        self,
        query: SearchQuery,
        filters: Optional[Dict[str, Any]] = None
    ) -> SearchResult:
        """Execute search using business directory"""
        import time
        start_time = time.time()
        
        await rate_limiter.acquire(self.name, self.rate_limit)
        
        execution_time = int((time.time() - start_time) * 1000)
        
        return SearchResult(
            source_name=self.name,
            urls=[],
            total_results=0,
            execution_time_ms=execution_time,
            metadata={"note": "No directory provider configured"},
            error="No business directory provider is configured",
        )
    
    async def health_check(self) -> bool:
        """Check if directory is accessible"""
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
            supported_filters=["industry", "country", "city"],
        )
