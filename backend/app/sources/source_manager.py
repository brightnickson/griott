"""
Source manager - Manages and orchestrates multiple search sources
"""
from typing import Dict, List, Optional, Any
from app.sources.base_source import SearchSource, SearchResult, SourceInfo
from app.sources.brave_search_source import BraveSearchSource
from app.sources.directory_source import DirectorySource
from app.discovery.schemas import SearchQuery


class SourceManager:
    """Manages multiple search sources and orchestrates searches"""
    
    def __init__(self):
        self.sources: Dict[str, SearchSource] = {}
        self._register_default_sources()
    
    def _register_default_sources(self):
        """Register default source adapters"""
        self.register_source(BraveSearchSource())
        self.register_source(DirectorySource())
    
    def register_source(self, source: SearchSource):
        """Register a new source"""
        self.sources[source.name] = source
    
    def get_source(self, name: str) -> Optional[SearchSource]:
        """Get a source by name"""
        return self.sources.get(name)
    
    def list_sources(self) -> List[SourceInfo]:
        """List all registered sources"""
        return [source.get_source_info() for source in self.sources.values()]
    
    def get_enabled_sources(self) -> List[SearchSource]:
        """Get all enabled sources"""
        return [s for s in self.sources.values() if s.is_enabled]
    
    async def search_all(
        self,
        query: SearchQuery,
        source_names: Optional[List[str]] = None,
        filters: Optional[Dict[str, Any]] = None
    ) -> Dict[str, SearchResult]:
        """
        Execute search across multiple sources
        
        Args:
            query: Structured search query
            source_names: List of source names to use (None = all enabled)
            filters: Additional filters
            
        Returns:
            Dictionary mapping source names to search results
        """
        results = {}
        
        # Determine which sources to use
        if source_names:
            sources_to_use = [self.get_source(name) for name in source_names if self.get_source(name)]
        else:
            sources_to_use = self.get_enabled_sources()
        
        # Execute searches in parallel
        import asyncio
        tasks = []
        for source in sources_to_use:
            task = source.search(query, filters)
            tasks.append((source.name, task))
        
        # Wait for all searches to complete
        for source_name, task in tasks:
            try:
                result = await task
                results[source_name] = result
            except Exception as e:
                results[source_name] = SearchResult(
                    source_name=source_name,
                    urls=[],
                    total_results=0,
                    execution_time_ms=0,
                    error=str(e),
                )
        
        return results
    
    async def health_check_all(self) -> Dict[str, bool]:
        """Check health of all sources"""
        results = {}
        
        for name, source in self.sources.items():
            try:
                results[name] = await source.health_check()
            except Exception:
                results[name] = False
        
        return results
    
    def get_source_by_type(self, source_type: str) -> List[SearchSource]:
        """Get all sources of a specific type"""
        return [s for s in self.sources.values() if s.source_type == source_type]


# Global source manager instance
source_manager = SourceManager()
