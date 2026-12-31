"""
Lead Enricher - Enrich leads from multiple sources
"""
from typing import Dict, Any, List, Optional


class LeadEnricher:
    """Enrich lead data by combining information from multiple sources"""
    
    @staticmethod
    def enrich_lead(
        base_lead: Dict[str, Any],
        additional_sources: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Enrich a base lead with information from additional sources
        
        Args:
            base_lead: Base lead data
            additional_sources: List of additional source data
            
        Returns:
            Enriched lead data
        """
        enriched = base_lead.copy()
        
        # Track source count
        enriched["source_count"] = len(additional_sources) + 1
        
        # Merge fields from all sources
        for source in additional_sources:
            enriched = LeadEnricher._merge_fields(enriched, source)
        
        return enriched
    
    @staticmethod
    def _merge_fields(base: Dict[str, Any], new: Dict[str, Any]) -> Dict[str, Any]:
        """Merge new data into base data"""
        merged = base.copy()
        
        # Prefer longer/more complete values for text fields
        text_fields = ["business_name", "description", "address"]
        for field in text_fields:
            new_value = new.get(field)
            if new_value:
                current_value = merged.get(field)
                if not current_value or len(new_value) > len(current_value):
                    merged[field] = new_value
        
        # Use first non-null value for specific fields
        single_value_fields = ["industry", "country", "city", "region", "business_type"]
        for field in single_value_fields:
            if not merged.get(field) and new.get(field):
                merged[field] = new[field]
        
        # Merge lists (services, products)
        list_fields = ["services", "products"]
        for field in list_fields:
            base_list = merged.get(field, [])
            new_list = new.get(field, [])
            if isinstance(base_list, list) and isinstance(new_list, list):
                merged[field] = list(set(base_list + new_list))
        
        # Merge contacts (deduplicate by value)
        base_contacts = merged.get("contacts", [])
        new_contacts = new.get("contacts", [])
        if isinstance(base_contacts, list) and isinstance(new_contacts, list):
            seen = {c.get("contact_value") for c in base_contacts}
            for contact in new_contacts:
                value = contact.get("contact_value")
                if value and value not in seen:
                    seen.add(value)
                    base_contacts.append(contact)
            merged["contacts"] = base_contacts
        
        # Merge social links (prefer non-null)
        social_fields = ["linkedin_url", "twitter_url", "facebook_url", "instagram_url"]
        for field in social_fields:
            if not merged.get(field) and new.get(field):
                merged[field] = new[field]
        
        # Merge other social URLs dict
        if new.get("other_social_urls"):
            base_social = merged.get("other_social_urls", {})
            new_social = new.get("other_social_urls", {})
            merged["other_social_urls"] = {**base_social, **new_social}
        
        return merged
    
    @staticmethod
    def calculate_data_quality_score(lead: Dict[str, Any]) -> float:
        """
        Calculate data quality score based on completeness
        
        Args:
            lead: Lead data
            
        Returns:
            Quality score (0-1)
        """
        required_fields = ["business_name", "industry", "country"]
        important_fields = ["city", "website", "description"]
        nice_to_have = ["address", "linkedin_url", "services"]
        
        score = 0.0
        
        # Required fields (high weight)
        for field in required_fields:
            if lead.get(field):
                score += 0.2
        
        # Important fields (medium weight)
        for field in important_fields:
            if lead.get(field):
                score += 0.1
        
        # Nice to have (low weight)
        for field in nice_to_have:
            if lead.get(field):
                score += 0.05
        
        # Contact information bonus
        contacts = lead.get("contacts", [])
        if contacts:
            score += 0.1
        
        return min(score, 1.0)
