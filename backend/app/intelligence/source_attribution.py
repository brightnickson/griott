"""
Source Attribution - Track which sources contributed to lead data
"""
from typing import Dict, Any, List, Optional


class SourceAttribution:
    """Track and manage source attribution for leads"""
    
    @staticmethod
    def create_attribution(
        source_name: str,
        source_type: str,
        confidence: float,
        contribution_details: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Create a source attribution record
        
        Args:
            source_name: Name of the source
            source_type: Type of source
            confidence: Confidence in the source (0-1)
            contribution_details: What information this source provided
            
        Returns:
            Attribution dictionary
        """
        return {
            "source_name": source_name,
            "source_type": source_type,
            "confidence": confidence,
            "contribution_details": contribution_details or {},
        }
    
    @staticmethod
    def track_field_contributions(
        extracted_data: Dict[str, Any],
        source_name: str
    ) -> Dict[str, Any]:
        """
        Track which fields were contributed by which source
        
        Args:
            extracted_data: Data extracted from source
            source_name: Name of the source
            
        Returns:
            Contribution details
        """
        contribution = {
            "source": source_name,
            "fields": [],
        }
        
        field_mapping = {
            "business_name": "name",
            "description": "description",
            "industry": "industry",
            "country": "country",
            "city": "city",
            "address": "address",
            "website": "website",
            "linkedin_url": "linkedin",
            "contacts": "contact_information",
        }
        
        for field, display_name in field_mapping.items():
            if extracted_data.get(field):
                contribution["fields"].append(display_name)
        
        return contribution
    
    @staticmethod
    def merge_attributions(attributions: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Merge multiple source attributions
        
        Args:
            attributions: List of source attributions
            
        Returns:
            Merged attribution summary
        """
        merged = {
            "sources": [],
            "total_sources": len(attributions),
            "field_sources": {},
        }
        
        for attr in attributions:
            merged["sources"].append({
                "name": attr["source_name"],
                "type": attr["source_type"],
                "confidence": attr["confidence"],
            })
            
            # Track field sources
            for field in attr.get("contribution_details", {}).get("fields", []):
                if field not in merged["field_sources"]:
                    merged["field_sources"][field] = []
                merged["field_sources"][field].append(attr["source_name"])
        
        return merged
    
    @staticmethod
    def calculate_source_confidence(
        source_type: str,
        data_quality: float,
        is_primary: bool = False
    ) -> float:
        """
        Calculate confidence score for a source
        
        Args:
            source_type: Type of source
            data_quality: Quality of extracted data (0-1)
            is_primary: Whether this is a primary/official source
            
        Returns:
            Confidence score (0-1)
        """
        base_confidence = 0.5
        
        # Source type adjustments
        source_confidence = {
            "registry": 0.9,  # Official registries are highly reliable
            "directory": 0.7,  # Business directories are moderately reliable
            "search_engine": 0.5,  # Search engines need verification
            "website": 0.6,  # Company's own website
            "social": 0.5,  # Social media profiles
        }
        
        base_confidence = source_confidence.get(source_type, 0.5)
        
        # Adjust by data quality
        base_confidence = base_confidence * (0.5 + 0.5 * data_quality)
        
        # Primary source boost
        if is_primary:
            base_confidence = min(base_confidence + 0.1, 1.0)
        
        return round(base_confidence, 4)
