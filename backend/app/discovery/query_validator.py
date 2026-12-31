"""
Query validator - Validate structured queries
"""
from typing import List, Optional
from app.discovery.schemas import SearchQuery


class QueryValidator:
    """Validate structured search queries"""
    
    VALID_ENTITY_TYPES = [
        "company",
        "organization",
        "person",
        "listing",
        "opportunity",
        "entity",
    ]
    VALID_FIELDS = ["name", "email", "phone", "website", "address", "linkedin", "description"]
    
    @staticmethod
    def validate(query: SearchQuery) -> tuple[bool, List[str]]:
        """Validate a search query and return (is_valid, errors)"""
        errors = []
        
        # Validate entity type
        if query.entity_type not in QueryValidator.VALID_ENTITY_TYPES:
            errors.append(f"Invalid entity_type: {query.entity_type}")
        
        # Validate target count
        if query.target_count < 1 or query.target_count > 1000:
            errors.append("target_count must be between 1 and 1000")
        
        # Validate required fields
        for field in query.required_fields:
            if field not in QueryValidator.VALID_FIELDS:
                errors.append(f"Invalid required_field: {field}")
        
        # Validate that at least one search criterion is provided
        has_criteria = (
            query.industry is not None or
            query.country is not None or
            query.city is not None or
            len(query.keywords) > 0 or
            len(query.services) > 0
        )
        
        if not has_criteria:
            errors.append("Query must have at least one search criterion (industry, location, keywords, or services)")
        
        return len(errors) == 0, errors
    
    @staticmethod
    def normalize(query: SearchQuery) -> SearchQuery:
        """Normalize a search query"""
        # Normalize country name
        if query.country:
            query.country = query.country.strip().title()
        
        # Normalize city name
        if query.city:
            query.city = query.city.strip().title()
        
        # Normalize industry
        if query.industry:
            query.industry = query.industry.strip().lower().replace(" ", "_")
        
        # Normalize keywords
        if query.keywords:
            query.keywords = [k.strip().lower() for k in query.keywords if k.strip()]
        
        # Normalize required fields
        if query.required_fields:
            query.required_fields = [f.strip().lower() for f in query.required_fields if f.strip()]
        
        return query
