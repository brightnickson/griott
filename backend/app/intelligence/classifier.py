"""
Lead Classifier - Classify leads by various attributes
"""
from typing import Optional, Dict, Any


class LeadClassifier:
    """Classify leads into categories"""
    
    # Industry classification keywords
    INDUSTRY_KEYWORDS = {
        "construction": ["construction", "building", "contractor", "architecture", "engineering"],
        "information_technology": ["software", "it", "technology", "computer", "programming", "development"],
        "manufacturing": ["manufacturing", "factory", "production", "industrial"],
        "retail": ["retail", "shop", "store", "sales", "commerce"],
        "healthcare": ["health", "medical", "hospital", "clinic", "pharmaceutical"],
        "finance": ["bank", "financial", "investment", "insurance", "accounting"],
        "education": ["education", "school", "university", "college", "training"],
        "logistics": ["logistics", "transport", "shipping", "delivery", "freight"],
        "agriculture": ["agriculture", "farming", "food", "crops", "livestock"],
        "hospitality": ["hotel", "restaurant", "tourism", "hospitality"],
    }
    
    # Business type classification
    BUSINESS_TYPE_KEYWORDS = {
        "limited_liability_company": ["ltd", "limited", "llc"],
        "corporation": ["corp", "corporation", "inc"],
        "partnership": ["partnership", "partners"],
        "sole_proprietorship": ["sole", "proprietor"],
    }
    
    @staticmethod
    def classify_industry(text: Optional[str], current_industry: Optional[str] = None) -> Optional[str]:
        """
        Classify industry from text
        
        Args:
            text: Text to analyze
            current_industry: Current industry (if already classified)
            
        Returns:
            Industry classification
        """
        if current_industry:
            return current_industry
        
        if not text:
            return None
        
        text_lower = text.lower()
        
        industry_scores = {}
        for industry, keywords in LeadClassifier.INDUSTRY_KEYWORDS.items():
            score = sum(1 for kw in keywords if kw in text_lower)
            if score > 0:
                industry_scores[industry] = score
        
        if industry_scores:
            return max(industry_scores, key=industry_scores.get)
        
        return None
    
    @staticmethod
    def classify_business_type(text: Optional[str]) -> Optional[str]:
        """
        Classify business type from text
        
        Args:
            text: Text to analyze
            
        Returns:
            Business type classification
        """
        if not text:
            return None
        
        text_lower = text.lower()
        
        for business_type, keywords in LeadClassifier.BUSINESS_TYPE_KEYWORDS.items():
            if any(kw in text_lower for kw in keywords):
                return business_type
        
        return None
    
    @staticmethod
    def classify_employee_count_range(text: Optional[str]) -> Optional[str]:
        """
        Classify employee count range from text
        
        Args:
            text: Text to analyze
            
        Returns:
            Employee count range
        """
        if not text:
            return None
        
        text_lower = text.lower()
        
        # Look for patterns like "10-50 employees", "50-100", etc.
        import re
        
        # Match number ranges
        range_match = re.search(r'(\d+)\s*[-–]\s*(\d+)\s*(?:employees|staff|people)', text_lower)
        if range_match:
            return f"{range_match.group(1)}-{range_match.group(2)}"
        
        # Match single number with "employees"
        single_match = re.search(r'(\d+)\s*(?:employees|staff|people)', text_lower)
        if single_match:
            num = int(single_match.group(1))
            if num < 10:
                return "1-10"
            elif num < 50:
                return "10-50"
            elif num < 100:
                return "50-100"
            elif num < 500:
                return "100-500"
            else:
                return "500+"
        
        # Look for descriptive terms
        if "startup" in text_lower or "small" in text_lower:
            return "1-10"
        elif "medium" in text_lower:
            return "50-100"
        elif "large" in text_lower:
            return "500+"
        
        return None
    
    @staticmethod
    def classify_all(lead: Dict[str, Any]) -> Dict[str, Any]:
        """
        Classify all attributes of a lead
        
        Args:
            lead: Lead data
            
        Returns:
            Dictionary with classifications
        """
        # Combine text sources for classification
        text_parts = [
            lead.get("business_name", ""),
            lead.get("description", ""),
            " ".join(lead.get("services", [])),
            " ".join(lead.get("products", [])),
        ]
        combined_text = " ".join(text_parts)
        
        classifications = {
            "industry": LeadClassifier.classify_industry(
                combined_text,
                lead.get("industry")
            ),
            "business_type": LeadClassifier.classify_business_type(
                combined_text
            ),
            "employee_count_range": LeadClassifier.classify_employee_count_range(
                combined_text
            ),
        }
        
        return classifications
