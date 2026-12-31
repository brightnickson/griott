"""
Deduplicator - Detect and merge duplicate business records
"""
from typing import List, Dict, Any, Optional
from app.intelligence.business_identifier import BusinessIdentifier


class Deduplicator:
    """Detect and merge duplicate business records"""
    
    @staticmethod
    def find_duplicates(
        businesses: List[Dict[str, Any]],
        similarity_threshold: float = 0.8
    ) -> List[List[Dict[str, Any]]]:
        """
        Find groups of duplicate businesses
        
        Args:
            businesses: List of business data
            similarity_threshold: Similarity threshold for matching
            
        Returns:
            List of duplicate groups
        """
        duplicate_groups = []
        processed = set()
        
        for i, business1 in enumerate(businesses):
            if i in processed:
                continue
            
            group = [business1]
            
            for j, business2 in enumerate(businesses):
                if i == j or j in processed:
                    continue
                
                if BusinessIdentifier.is_same_business(business1, business2):
                    group.append(business2)
                    processed.add(j)
            
            if len(group) > 1:
                duplicate_groups.append(group)
            
            processed.add(i)
        
        return duplicate_groups
    
    @staticmethod
    def merge_duplicate_group(group: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Merge a group of duplicate businesses into a single record
        
        Args:
            group: List of duplicate business records
            
        Returns:
            Merged business record
        """
        if not group:
            return {}
        
        # Use the first record as base
        merged = group[0].copy()
        
        # Merge fields from all records, preferring non-null values
        for field in ["business_name", "description", "industry", "country", "city", "address", "website"]:
            values = [b.get(field) for b in group if b.get(field)]
            if values:
                # Use the longest/most complete value
                merged[field] = max(values, key=lambda x: len(str(x)) if x else 0)
        
        # Merge contacts (collect all unique)
        all_contacts = []
        for business in group:
            contacts = business.get("contacts", [])
            all_contacts.extend(contacts)
        
        # Deduplicate contacts
        seen = set()
        unique_contacts = []
        for contact in all_contacts:
            contact_value = contact.get("contact_value", "")
            if contact_value and contact_value not in seen:
                seen.add(contact_value)
                unique_contacts.append(contact)
        
        merged["contacts"] = unique_contacts
        
        # Merge social links
        social_links = {}
        for business in group:
            for platform, url in business.items():
                if platform.startswith(("linkedin", "twitter", "facebook", "instagram")):
                    if url and not social_links.get(platform):
                        social_links[platform] = url
        
        merged.update(social_links)
        
        # Track source count
        merged["source_count"] = len(group)
        
        return merged
    
    @staticmethod
    def deduplicate_businesses(
        businesses: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Deduplicate a list of businesses
        
        Args:
            businesses: List of business records
            
        Returns:
            Deduplicated list
        """
        duplicate_groups = Deduplicator.find_duplicates(businesses)
        
        # Track which businesses are in duplicate groups
        in_duplicate = set()
        for group in duplicate_groups:
            for business in group:
                in_duplicate.add(id(business))
        
        # Process duplicates
        deduplicated = []
        processed_ids = set()
        
        for group in duplicate_groups:
            merged = Deduplicator.merge_duplicate_group(group)
            deduplicated.append(merged)
            for business in group:
                processed_ids.add(id(business))
        
        # Add non-duplicate businesses
        for business in businesses:
            if id(business) not in processed_ids:
                deduplicated.append(business)
        
        return deduplicated
