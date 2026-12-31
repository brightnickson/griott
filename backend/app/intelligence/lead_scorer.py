"""
Lead Scorer - Calculate lead relevance scores
"""
from typing import Dict, Any, Optional
from app.core.config import settings


class LeadScorer:
    """Calculate lead scores based on various criteria"""
    
    # Default scoring weights
    DEFAULT_WEIGHTS = {
        "industry_match": 0.25,
        "geographic_match": 0.20,
        "business_activity": 0.15,
        "website_opportunity": 0.20,
        "contact_availability": 0.10,
        "information_completeness": 0.10,
    }
    
    @staticmethod
    def calculate_score(
        lead: Dict[str, Any],
        search_query: Dict[str, Any],
        weights: Optional[Dict[str, float]] = None
    ) -> Dict[str, Any]:
        """
        Calculate lead score based on search criteria
        
        Args:
            lead: Lead data
            search_query: Original search query
            weights: Custom scoring weights
            
        Returns:
            Dictionary with score breakdown
        """
        if weights is None:
            weights = LeadScorer.DEFAULT_WEIGHTS
        
        scores = {}
        
        # Industry match score
        scores["industry_match"] = LeadScorer._score_industry_match(
            lead.get("industry"),
            search_query.get("industry")
        )
        
        # Geographic match score
        scores["geographic_match"] = LeadScorer._score_geographic_match(
            lead.get("country"),
            lead.get("city"),
            search_query.get("country"),
            search_query.get("city")
        )
        
        # Business activity score
        scores["business_activity"] = LeadScorer._score_business_activity(lead)
        
        # Website opportunity score
        scores["website_opportunity"] = LeadScorer._score_website_opportunity(lead)
        
        # Contact availability score
        scores["contact_availability"] = LeadScorer._score_contact_availability(lead)
        
        # Information completeness score
        scores["information_completeness"] = LeadScorer._score_completeness(lead)
        
        # Calculate weighted overall score
        overall_score = sum(
            scores[key] * weights.get(key, 0)
            for key in scores
        )
        
        scores["overall_score"] = round(overall_score, 4)
        
        # Generate explanation
        scores["score_explanation"] = LeadScorer._generate_explanation(scores, weights)
        
        return scores
    
    @staticmethod
    def _score_industry_match(lead_industry: Optional[str], query_industry: Optional[str]) -> float:
        """Score industry match"""
        if not query_industry:
            return 0.5  # Neutral if no industry specified
        
        if not lead_industry:
            return 0.0
        
        # Exact match
        if lead_industry.lower() == query_industry.lower():
            return 1.0
        
        # Partial match (contains)
        if query_industry.lower() in lead_industry.lower():
            return 0.7
        
        # No match
        return 0.0
    
    @staticmethod
    def _score_geographic_match(
        lead_country: Optional[str],
        lead_city: Optional[str],
        query_country: Optional[str],
        query_city: Optional[str]
    ) -> float:
        """Score geographic match"""
        score = 0.0
        
        # Country match
        if query_country and lead_country:
            if lead_country.lower() == query_country.lower():
                score += 0.7
            else:
                return 0.0  # Country mismatch is a dealbreaker
        
        # City match
        if query_city and lead_city:
            if lead_city.lower() == query_city.lower():
                score += 0.3
        
        # If no location specified, give neutral score
        if not query_country and not query_city:
            return 0.5
        
        return min(score, 1.0)
    
    @staticmethod
    def _score_business_activity(lead: Dict[str, Any]) -> float:
        """Score based on evidence of business activity"""
        score = 0.0
        
        # Has description
        if lead.get("description"):
            score += 0.3
        
        # Has services or products
        if lead.get("services") or lead.get("products"):
            score += 0.3
        
        # Has year established (indicates established business)
        if lead.get("year_established"):
            score += 0.2
        
        # Has business type
        if lead.get("business_type"):
            score += 0.2
        
        return min(score, 1.0)
    
    @staticmethod
    def _score_website_opportunity(lead: Dict[str, Any]) -> float:
        """Score website opportunity (no website = opportunity)"""
        has_website = lead.get("has_website", False)
        website = lead.get("website")
        
        if not has_website or not website:
            return 1.0  # High opportunity if no website
        
        # If has website, check quality indicators
        score = 0.3  # Base score for having a website
        
        # Check for modern indicators
        if lead.get("linkedin_url"):
            score += 0.3
        
        if lead.get("other_social_urls"):
            score += 0.2
        
        return min(score, 1.0)
    
    @staticmethod
    def _score_contact_availability(lead: Dict[str, Any]) -> float:
        """Score based on contact information availability"""
        contacts = lead.get("contacts", [])
        score = 0.0
        
        # Has email
        has_email = any(c.get("contact_type") == "email" for c in contacts)
        if has_email:
            score += 0.5
        
        # Has phone
        has_phone = any(c.get("contact_type") == "phone" for c in contacts)
        if has_phone:
            score += 0.5
        
        return score
    
    @staticmethod
    def _score_completeness(lead: Dict[str, Any]) -> float:
        """Score based on information completeness"""
        required_fields = [
            "business_name", "industry", "country", "city", "website"
        ]
        optional_fields = [
            "description", "address", "linkedin_url", "services", "products"
        ]
        
        score = 0.0
        
        # Required fields (more weight)
        for field in required_fields:
            if lead.get(field):
                score += 0.1
        
        # Optional fields (less weight)
        for field in optional_fields:
            if lead.get(field):
                score += 0.05
        
        return min(score, 1.0)
    
    @staticmethod
    def _generate_explanation(scores: Dict[str, float], weights: Dict[str, float]) -> str:
        """Generate human-readable score explanation"""
        explanations = []
        
        if scores["industry_match"] >= 0.8:
            explanations.append("Strong industry match")
        elif scores["industry_match"] >= 0.5:
            explanations.append("Partial industry match")
        
        if scores["geographic_match"] >= 0.8:
            explanations.append("Excellent location match")
        elif scores["geographic_match"] >= 0.5:
            explanations.append("Good location match")
        
        if scores["website_opportunity"] >= 0.8:
            explanations.append("High website opportunity")
        
        if scores["contact_availability"] >= 0.8:
            explanations.append("Good contact availability")
        
        if scores["information_completeness"] >= 0.7:
            explanations.append("Complete information")
        
        if not explanations:
            return "Limited information available"
        
        return ". ".join(explanations) + "."
