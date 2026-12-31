"""
Business Identifier - Identify unique businesses across sources
"""
from typing import Optional, Dict, Any
from urllib.parse import urlparse
import re


class BusinessIdentifier:
    """Identify unique businesses from extracted information"""
    
    @staticmethod
    def normalize_business_name(name: Optional[str]) -> Optional[str]:
        """
        Normalize business name for comparison
        
        Args:
            name: Business name to normalize
            
        Returns:
            Normalized name
        """
        if not name:
            return None
        
        # Convert to lowercase
        normalized = name.lower()
        
        # Remove common legal suffixes
        suffixes = [
            r'\s+(?:ltd|limited|llc|inc|corp|corporation|gmbh|pty|plc)\.?\s*$',
            r'\s+(?:co|company)\.?\s*$',
        ]
        
        for suffix in suffixes:
            normalized = re.sub(suffix, '', normalized, flags=re.IGNORECASE)
        
        # Remove special characters and extra spaces
        normalized = re.sub(r'[^a-z0-9\s]', '', normalized)
        normalized = re.sub(r'\s+', ' ', normalized).strip()
        
        return normalized
    
    @staticmethod
    def extract_domain(url: Optional[str]) -> Optional[str]:
        """Extract domain from URL"""
        if not url:
            return None
        
        try:
            parsed = urlparse(url)
            domain = parsed.hostname
            if domain:
                # Remove www.
                domain = domain.replace("www.", "")
                return domain.lower()
        except Exception:
            pass
        
        return None
    
    @staticmethod
    def generate_business_fingerprint(
        business_name: Optional[str],
        website: Optional[str] = None,
        email: Optional[str] = None,
        phone: Optional[str] = None
    ) -> str:
        """
        Generate a unique fingerprint for a business
        
        Args:
            business_name: Business name
            website: Website URL
            email: Email address
            phone: Phone number
            
        Returns:
            Fingerprint string
        """
        components = []
        
        if business_name:
            normalized_name = BusinessIdentifier.normalize_business_name(business_name)
            if normalized_name:
                components.append(f"name:{normalized_name}")
        
        if website:
            domain = BusinessIdentifier.extract_domain(website)
            if domain:
                components.append(f"domain:{domain}")
        
        if email:
            # Extract domain from email
            email_domain = email.split("@")[-1].lower()
            components.append(f"email_domain:{email_domain}")
        
        if phone:
            # Normalize phone (remove non-digits)
            normalized_phone = re.sub(r'\D', '', phone)
            if len(normalized_phone) >= 10:
                # Use last 10 digits
                components.append(f"phone:{normalized_phone[-10:]}")
        
        if not components:
            return ""
        
        return "|".join(components)
    
    @staticmethod
    def calculate_similarity(
        name1: Optional[str],
        name2: Optional[str],
        threshold: float = 0.8
    ) -> float:
        """
        Calculate similarity between two business names
        
        Args:
            name1: First business name
            name2: Second business name
            threshold: Minimum similarity threshold
            
        Returns:
            Similarity score (0-1)
        """
        if not name1 or not name2:
            return 0.0
        
        norm1 = BusinessIdentifier.normalize_business_name(name1)
        norm2 = BusinessIdentifier.normalize_business_name(name2)
        
        if not norm1 or not norm2:
            return 0.0
        
        # Simple Jaccard similarity on word sets
        words1 = set(norm1.split())
        words2 = set(norm2.split())
        
        if not words1 or not words2:
            return 0.0
        
        intersection = len(words1 & words2)
        union = len(words1 | words2)
        
        if union == 0:
            return 0.0
        
        return intersection / union
    
    @staticmethod
    def is_same_business(
        business1: Dict[str, Any],
        business2: Dict[str, Any]
    ) -> bool:
        """
        Determine if two business records represent the same business
        
        Args:
            business1: First business data
            business2: Second business data
            
        Returns:
            True if likely the same business
        """
        # Check website domain match (strong indicator)
        domain1 = BusinessIdentifier.extract_domain(business1.get("website"))
        domain2 = BusinessIdentifier.extract_domain(business2.get("website"))
        
        if domain1 and domain2 and domain1 == domain2:
            return True
        
        # Check email domain match
        email1 = business1.get("email")
        email2 = business2.get("email")
        
        if email1 and email2:
            domain1 = email1.split("@")[-1].lower()
            domain2 = email2.split("@")[-1].lower()
            if domain1 == domain2:
                return True
        
        # Check name similarity
        name1 = business1.get("business_name")
        name2 = business2.get("business_name")
        
        if name1 and name2:
            similarity = BusinessIdentifier.calculate_similarity(name1, name2)
            if similarity >= 0.8:
                # Additional check: location match
                loc1 = business1.get("city", "")
                loc2 = business2.get("city", "")
                if loc1.lower() == loc2.lower():
                    return True
        
        return False
