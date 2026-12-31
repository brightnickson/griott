"""
Base source adapter interface
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from pydantic import BaseModel
from app.discovery.schemas import SearchQuery


class DiscoveredURL(BaseModel):
    """A discovered URL from a source"""
    url: str
    title: Optional[str] = None
    snippet: Optional[str] = None
    relevance_score: float = 0.0
    source_metadata: Optional[Dict[str, Any]] = None


class SearchResult(BaseModel):
    """Result from a source search"""
    source_name: str
    urls: List[DiscoveredURL]
    total_results: int
    execution_time_ms: int
    metadata: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


class SourceInfo(BaseModel):
    """Information about a source"""
    name: str
    source_type: str
    description: str
    is_enabled: bool
    requires_api_key: bool
    rate_limit: Optional[int] = None
    supported_filters: List[str]


class SearchSource(ABC):
    """Abstract base class for all search sources"""
    
    def __init__(self):
        self.name = self.__class__.__name__
        self.source_type = "base"
        self.description = "Base source adapter"
        self.is_enabled = True
        self.requires_api_key = False
        self.rate_limit = None
    
    @abstractmethod
    async def search(
        self,
        query: SearchQuery,
        filters: Optional[Dict[str, Any]] = None
    ) -> SearchResult:
        """
        Execute a search and return discovered URLs
        
        Args:
            query: Structured search query
            filters: Additional filters for the search
            
        Returns:
            SearchResult containing discovered URLs
        """
        pass
    
    @abstractmethod
    async def health_check(self) -> bool:
        """
        Check if the source is accessible and healthy
        
        Returns:
            True if healthy, False otherwise
        """
        pass
    
    def get_source_info(self) -> SourceInfo:
        """
        Return source metadata
        
        Returns:
            SourceInfo object with source details
        """
        return SourceInfo(
            name=self.name,
            source_type=self.source_type,
            description=self.description,
            is_enabled=self.is_enabled,
            requires_api_key=self.requires_api_key,
            rate_limit=self.rate_limit,
            supported_filters=[],
        )
    
    def build_search_query(self, query: SearchQuery) -> str:
        """
        Build a search query string from the structured query
        
        Args:
            query: Structured search query
            
        Returns:
            Search query string
        """
        if query.original_query:
            return query.original_query.strip()

        parts = []
        
        if query.industry:
            parts.append(query.industry.replace("_", " "))
        
        if query.services:
            parts.extend(query.services)
        
        if query.keywords:
            parts.extend(query.keywords)
        
        if query.country:
            parts.append(query.country)
        
        if query.city:
            parts.append(query.city)
        
        return " ".join(parts)
    
    def apply_location_filter(self, query_str: str, query: SearchQuery) -> str:
        """Apply location filters to the query string"""
        location_parts = []
        
        if query.country:
            location_parts.append(query.country)
        
        if query.city:
            location_parts.append(query.city)
        
        if location_parts:
            return f"{query_str} {' '.join(location_parts)}"
        
        return query_str
