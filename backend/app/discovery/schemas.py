"""
Query schemas for structured search queries
"""
from pydantic import BaseModel, Field
from typing import Literal, Optional, List, Dict, Any


class SearchQuery(BaseModel):
    """Structured search query"""
    search_intent: Literal["seller", "buyer", "qualification", "need", "general", "learner"] = Field(
        default="general",
        description="Internally inferred intent of the natural-language request",
    )
    entity_type: str = Field(default="organization", description="Inferred target entity type")
    target_type: str = Field(default="organization", description="Flexible description of the target")
    original_query: Optional[str] = Field(None, description="Original user query, preserved for source search")
    search_phrases: List[str] = Field(default_factory=list, description="Focused web-search query strategies")
    plan_confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    industry: Optional[str] = Field(None, description="Industry or sector")
    services: Optional[List[str]] = Field(default_factory=list, description="Services offered")
    products: Optional[List[str]] = Field(default_factory=list, description="Products offered")
    country: Optional[str] = Field(None, description="Country to search in")
    city: Optional[str] = Field(None, description="City to search in")
    region: Optional[str] = Field(None, description="Region or state")
    target_count: int = Field(default=100, ge=1, le=1000, description="Target number of results")
    required_fields: Optional[List[str]] = Field(
        default_factory=list,
        description="Required fields (e.g., email, phone, website)"
    )
    keywords: Optional[List[str]] = Field(default_factory=list, description="Additional keywords")
    exclude_keywords: Optional[List[str]] = Field(default_factory=list, description="Keywords to exclude")
    source_preferences: Optional[List[str]] = Field(default_factory=list, description="Preferred sources")
    filters: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Additional filters")


class QueryInterpretation(BaseModel):
    """Result of query interpretation"""
    original_query: str
    structured_query: SearchQuery
    confidence: float = Field(ge=0.0, le=1.0, description="Confidence in interpretation")
    interpretation_notes: Optional[List[str]] = Field(default_factory=list)
    suggested_sources: Optional[List[str]] = Field(default_factory=list)


class SearchFilter(BaseModel):
    """Search filters"""
    industry: Optional[str] = None
    country: Optional[str] = None
    city: Optional[str] = None
    has_website: Optional[bool] = None
    has_contact_info: Optional[bool] = None
    min_score: Optional[float] = Field(None, ge=0.0, le=1.0)
