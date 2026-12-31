"""
Query parser - Parse natural language queries into structured queries
"""
import re
from typing import Optional, List
from app.discovery.schemas import SearchQuery, QueryInterpretation


class QueryPlanner:
    """Infer discovery intent and web-search strategies from an open-ended query."""

    BUYER_PATTERNS = (
        r"\b(?:want|wants|looking|seeking|trying)\s+to\s+(?:buy|purchase)\b",
        r"\b(?:buyers?|purchase intent|buying intent|in the market for)\b",
    )
    SELLER_PATTERNS = (
        r"\b(?:selling|sell|for sale|seller|sellers|classifieds?|advertis(?:e|ing))\b",
    )
    QUALIFICATION_PATTERNS = (
        r"\b(?:completed|finished|earned|certified|certificate|certification|"
        r"course|graduates?|beginner|learning|trained)\b",
    )
    NEED_PATTERNS = (
        r"\b(?:need|needs|may need|looking for|seeking|require|requires|"
        r"tenders?|procurement|requests? for proposals?|rfps?|rfqs?)\b",
    )

    @staticmethod
    def _matches(query: str, patterns: tuple[str, ...]) -> bool:
        return any(re.search(pattern, query, re.IGNORECASE) for pattern in patterns)

    @classmethod
    def infer_intent(cls, query: str) -> str:
        if cls._matches(query, cls.BUYER_PATTERNS):
            return "buyer"
        if cls._matches(query, cls.SELLER_PATTERNS):
            return "seller"
        if cls._matches(query, cls.QUALIFICATION_PATTERNS):
            return "qualification"
        if cls._matches(query, cls.NEED_PATTERNS):
            return "need"
        return "general"

    @staticmethod
    def infer_target_type(query: str) -> tuple[str, str]:
        text = query.lower()
        if re.search(r"\b(?:people|persons|individuals|professionals|learners|job seekers)\b", text):
            return "person", "people"
        if re.search(r"\b(?:cars?|vehicles?|items?|products?|properties|rentals?)\b", text):
            return "listing", "listings"
        if re.search(r"\b(?:tenders?|rfp|rfqs?|procurement|opportunities|contracts?)\b", text):
            return "opportunity", "opportunities"
        if re.search(r"\b(?:companies|businesses|organizations|organisations|firms|suppliers)\b", text):
            return "organization", "organizations"
        return "entity", "matching results"

    @staticmethod
    def build_search_phrase(query: str, intent: str, target_type: str) -> str:
        phrase = re.sub(r"\s+", " ", query).strip()
        strategy_terms = {
            "buyer": '"looking to buy" OR "want to buy" OR "seeking to purchase"',
            "seller": '"for sale" OR selling OR seller',
            "qualification": '"I completed" OR "I earned" OR "proud to announce" OR "earned my certificate" OR "completed the course"',
            "need": '"looking for" OR seeking OR requirement OR tender',
            "general": "",
            "learner": 'completed OR certificate OR certification',
        }
        extra = strategy_terms.get(intent, "")
        target_hint = {
            "person": "person OR individual",
            "listing": "listing OR advertisement",
            "opportunity": "notice OR opportunity",
            "organization": "organization OR company",
            "entity": "",
        }.get(target_type, "")
        additions = " ".join(part for part in (extra, target_hint) if part)
        return f"{phrase} {additions}".strip()


class QueryParser:
    """Parse natural language queries into structured search queries"""
    
    # Common industry keywords
    INDUSTRY_KEYWORDS = {
        "construction": "construction",
        "it": "information_technology",
        "information technology": "information_technology",
        "tech": "information_technology",
        "software": "information_technology",
        "cybersecurity": "cybersecurity",
        "cyber security": "cybersecurity",
        "manufacturing": "manufacturing",
        "retail": "retail",
        "healthcare": "healthcare",
        "health care": "healthcare",
        "finance": "finance",
        "financial": "finance",
        "education": "education",
        "logistics": "logistics",
        "transportation": "transportation",
        "agriculture": "agriculture",
        "real estate": "real_estate",
        "hospitality": "hospitality",
        "telecommunications": "telecommunications",
        "telecom": "telecommunications",
    }
    
    # Common country names
    COUNTRIES = {
        "ghana": "Ghana",
        "nigeria": "Nigeria",
        "kenya": "Kenya",
        "south africa": "South Africa",
        "usa": "United States",
        "united states": "United States",
        "uk": "United Kingdom",
        "united kingdom": "United Kingdom",
        "germany": "Germany",
        "france": "France",
        "canada": "Canada",
        "australia": "Australia",
    }
    
    # Common Ghanaian cities
    GHANA_CITIES = {
        "accra": "Accra",
        "kumasi": "Kumasi",
        "tamale": "Tamale",
        "takoradi": "Takoradi",
        "cape coast": "Cape Coast",
    }
    
    @staticmethod
    def extract_number(text: str) -> Optional[int]:
        """Extract a number from text"""
        # Match patterns like "100 companies", "find 50", etc.
        match = re.search(r'\b(\d+)\b', text)
        if match:
            return int(match.group(1))
        return None
    
    @staticmethod
    def extract_industry(text: str) -> Optional[str]:
        """Extract industry from text"""
        text_lower = text.lower()
        for keyword, industry in QueryParser.INDUSTRY_KEYWORDS.items():
            if re.search(rf"\b{re.escape(keyword)}\b", text_lower):
                return industry
        return None
    
    @staticmethod
    def extract_location(text: str) -> tuple[Optional[str], Optional[str], Optional[str]]:
        """Extract country, city, and region from text"""
        text_lower = text.lower()
        country = None
        city = None
        
        # Check for countries
        for keyword, country_name in QueryParser.COUNTRIES.items():
            if keyword in text_lower:
                country = country_name
                break
        
        # Check for Ghanaian cities if country is Ghana
        if country == "Ghana":
            for keyword, city_name in QueryParser.GHANA_CITIES.items():
                if keyword in text_lower:
                    city = city_name
                    break
        
        return country, city, None
    
    @staticmethod
    def extract_contact_requirements(text: str) -> List[str]:
        """Extract required contact information"""
        text_lower = text.lower()
        required_fields = []
        
        if "email" in text_lower:
            required_fields.append("email")
        if "phone" in text_lower or "telephone" in text_lower:
            required_fields.append("phone")
        if "website" in text_lower:
            required_fields.append("website")
        if "contact" in text_lower:
            required_fields.extend(["email", "phone"])
        
        return required_fields
    
    @staticmethod
    def extract_keywords(text: str) -> List[str]:
        """Extract additional keywords from text"""
        # Simple keyword extraction - remove common words
        stop_words = {
            "find", "search", "look", "for", "in", "at", "that", "have", "has",
            "with", "and", "or", "the", "a", "an", "companies", "company",
            "business", "businesses", "need", "may", "publicly", "available",
        }
        
        words = re.findall(r'\b\w+\b', text.lower())
        keywords = [w for w in words if w not in stop_words and len(w) > 2]
        
        # Remove industry and location keywords (already extracted)
        keywords = [k for k in keywords if k not in QueryParser.INDUSTRY_KEYWORDS]
        keywords = [k for k in keywords if k not in QueryParser.COUNTRIES]
        keywords = [k for k in keywords if k not in QueryParser.GHANA_CITIES]
        
        return list(dict.fromkeys(keywords))
    
    @classmethod
    def parse(
        cls,
        query: str,
        search_intent: Optional[str] = None,
    ) -> QueryInterpretation:
        """Parse a natural language query into a structured query"""
        intent = search_intent or QueryPlanner.infer_intent(query)
        entity_type, target_type = QueryPlanner.infer_target_type(query)
        phrase = QueryPlanner.build_search_phrase(query, intent, entity_type)
        
        # Extract components
        target_count = cls.extract_number(query) or 100
        industry = cls.extract_industry(query)
        country, city, region = cls.extract_location(query)
        required_fields = cls.extract_contact_requirements(query)
        keywords = cls.extract_keywords(query)
        
        # Build structured query
        structured_query = SearchQuery(
            search_intent=intent,
            entity_type=entity_type,
            target_type=target_type,
            original_query=query,
            search_phrases=[phrase],
            plan_confidence=0.7 if intent != "general" or entity_type != "entity" else 0.45,
            industry=industry,
            country=country,
            city=city,
            region=region,
            target_count=target_count,
            required_fields=required_fields,
            keywords=keywords,
        )
        
        # Calculate confidence based on how much we extracted
        confidence = structured_query.plan_confidence
        if industry:
            confidence += 0.2
        if country:
            confidence += 0.15
        if city:
            confidence += 0.1
        if required_fields:
            confidence += 0.05
        
        confidence = min(confidence, 1.0)
        
        # Generate interpretation notes
        notes = []
        notes.append(f"Inferred intent: {intent}")
        notes.append(f"Inferred target: {target_type}")
        if industry:
            notes.append(f"Detected industry: {industry}")
        if country:
            notes.append(f"Detected country: {country}")
        if city:
            notes.append(f"Detected city: {city}")
        if required_fields:
            notes.append(f"Required contact fields: {', '.join(required_fields)}")
        
        # Suggest sources based on query
        suggested_sources = ["search_engine"]
        if industry:
            suggested_sources.append("directory")
        
        return QueryInterpretation(
            original_query=query,
            structured_query=structured_query,
            confidence=confidence,
            interpretation_notes=notes,
            suggested_sources=suggested_sources,
        )
