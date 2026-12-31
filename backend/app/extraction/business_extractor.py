"""
Business Information Extractor
"""
from typing import Dict, Any, Optional, List
import re
from urllib.parse import urlparse


class BusinessExtractor:
    """Extract business information from crawled content"""
    
    # Common business name patterns
    BUSINESS_PATTERNS = [
        r'(?:company|ltd|limited|llc|inc|corp|corporation|gmbh|pty|plc)\.?\s*$',
        r'^[A-Z][a-zA-Z\s&]+(?:\s+(?:Company|Ltd|Limited|LLC|Inc|Corp|GmbH|Pty|PLC))',
    ]
    
    # Industry keywords mapping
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
    }

    @staticmethod
    def extract_structured_business_entity(
        structured_data: Any,
    ) -> Optional[Dict[str, Any]]:
        """Return an explicitly declared organization/business structured-data node."""
        pending = list(structured_data) if isinstance(structured_data, list) else [structured_data]
        while pending:
            item = pending.pop()
            if isinstance(item, list):
                pending.extend(item)
                continue
            if not isinstance(item, dict):
                continue

            graph = item.get("@graph")
            if isinstance(graph, list):
                pending.extend(graph)

            entity_type = item.get("@type", [])
            if isinstance(entity_type, str):
                entity_type = [entity_type]
            entity_types = {
                str(value).rsplit("/", 1)[-1]
                for value in entity_type
            }
            is_business = any(
                kind in {"Organization", "Corporation", "LocalBusiness"}
                or kind.endswith("Business")
                for kind in entity_types
            )
            name = item.get("name")
            if is_business and isinstance(name, str) and name.strip():
                return item

        return None

    @staticmethod
    def extract_structured_business_name(structured_data: Any) -> Optional[str]:
        """Return an organization name explicitly declared in page structured data."""
        entity = BusinessExtractor.extract_structured_business_entity(structured_data)
        name = entity.get("name") if entity else None
        return name.strip() if isinstance(name, str) and name.strip() else None

    @staticmethod
    def extract_business_name(
        title: Optional[str],
        text: Optional[str],
        url: Optional[str] = None
    ) -> Optional[str]:
        """Extract business name from title, text, or URL"""
        # Try title first
        if title:
            # Remove common suffixes for cleaner name
            name = re.sub(r'\s*[-–|]\s*.*$', '', title)  # Remove text after dash/pipe
            name = re.sub(r'\s*\|\s*.*$', '', name)
            name = name.strip()
            if len(name) > 3:
                return name
        
        # Try URL domain
        if url:
            domain = urlparse(url).hostname
            if domain:
                # Remove www. and TLD
                name = domain.replace("www.", "").split(".")[0]
                name = name.replace("-", " ").replace("_", " ")
                name = "".join(word.capitalize() for word in name.split())
                if len(name) > 3:
                    return name
        
        # Try to extract from text (first sentence with company-like words)
        if text:
            sentences = text.split(". ")
            for sentence in sentences[:5]:  # Check first 5 sentences
                for pattern in BusinessExtractor.BUSINESS_PATTERNS:
                    if re.search(pattern, sentence, re.IGNORECASE):
                        # Extract the potential name
                        words = sentence.split()
                        name = " ".join(words[:5])  # Take first 5 words
                        return name.strip()
        
        return None
    
    @staticmethod
    def extract_industry(text: Optional[str], keywords: Optional[List[str]] = None) -> Optional[str]:
        """Extract industry from text and keywords"""
        if not text:
            return None
        
        text_lower = text.lower()
        
        # Check keywords first if provided
        if keywords:
            for keyword in keywords:
                for industry, industry_keywords in BusinessExtractor.INDUSTRY_KEYWORDS.items():
                    if keyword.lower() in industry_keywords:
                        return industry
        
        # Check text content
        industry_scores = {}
        for industry, industry_keywords in BusinessExtractor.INDUSTRY_KEYWORDS.items():
            score = sum(1 for kw in industry_keywords if kw in text_lower)
            if score > 0:
                industry_scores[industry] = score
        
        if industry_scores:
            return max(industry_scores, key=industry_scores.get)
        
        return None
    
    @staticmethod
    def extract_description(text: Optional[str], max_length: int = 500) -> Optional[str]:
        """Extract business description from text"""
        if not text:
            return None
        
        # Try to find first meaningful paragraph
        paragraphs = text.split("\n\n")
        for paragraph in paragraphs:
            paragraph = paragraph.strip()
            if len(paragraph) > 50 and len(paragraph) < max_length * 2:
                # Clean up
                description = re.sub(r'\s+', ' ', paragraph)
                if len(description) > max_length:
                    description = description[:max_length] + "..."
                return description
        
        # Fallback to first sentence
        sentences = text.split(". ")
        if sentences:
            description = sentences[0].strip()
            if len(description) > max_length:
                description = description[:max_length] + "..."
            return description
        
        return None
    
    @staticmethod
    def extract_location(text: Optional[str]) -> Dict[str, Optional[str]]:
        """Extract location information (country, city, address)"""
        if not text:
            return {"country": None, "city": None, "address": None}
        
        # Common Ghanaian cities
        ghana_cities = ["accra", "kumasi", "tamale", "takoradi", "cape coast", "tema", "sunyani"]
        
        # Common country names
        countries = ["ghana", "nigeria", "kenya", "south africa", "united states", "uk", "united kingdom"]
        
        text_lower = text.lower()
        
        # Extract city
        city = None
        for gc in ghana_cities:
            if gc in text_lower:
                city = gc.capitalize()
                break
        
        # Extract country
        country = None
        for c in countries:
            if c in text_lower:
                country = c.replace("_", " ").title()
                break
        
        # Try to extract address (look for address-like patterns)
        address = None
        address_patterns = [
            r'\d+\s+[A-Za-z\s]+(?:Street|St|Road|Rd|Avenue|Ave|Lane|Ln|Drive|Dr)\b',
            r'P\.O\. Box\s+\d+',
        ]
        
        for pattern in address_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                address = match.group(0)
                break
        
        return {
            "country": country,
            "city": city,
            "address": address,
        }
    
    @staticmethod
    def extract_website(url: Optional[str]) -> Optional[str]:
        """Extract and normalize website URL"""
        if not url:
            return None
        
        # Ensure scheme
        if not url.startswith(("http://", "https://")):
            url = "http://" + url
        
        return url
    
    @staticmethod
    def extract_social_links(business_info: Dict[str, Any]) -> Dict[str, Optional[str]]:
        """Extract social media links from business info"""
        social_links = business_info.get("social_links", {})
        
        return {
            "linkedin": social_links.get("linkedin"),
            "twitter": social_links.get("twitter"),
            "facebook": social_links.get("facebook"),
            "instagram": social_links.get("instagram"),
        }
    
    @staticmethod
    def extract_services(text: Optional[str]) -> List[str]:
        """Extract services offered from text"""
        if not text:
            return []
        
        # Common service keywords
        service_keywords = [
            "consulting", "development", "design", "marketing", "sales",
            "support", "maintenance", "training", "implementation", "integration",
            "hosting", "security", "analysis", "management", "optimization",
        ]
        
        text_lower = text.lower()
        found_services = [kw for kw in service_keywords if kw in text_lower]
        
        return found_services
    
    @staticmethod
    def extract_from_crawled_data(crawled_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Extract business information from crawled data
        
        Args:
            crawled_data: Data returned by crawler
            
        Returns:
            Dictionary with extracted business information
        """
        business_info = crawled_data.get("business_info", {})
        structured_entity = BusinessExtractor.extract_structured_business_entity(
            business_info.get("structured_data")
        )
        
        # Extract components
        business_name = (
            structured_entity.get("name")
            if structured_entity
            else BusinessExtractor.extract_business_name(
                crawled_data.get("title"),
                crawled_data.get("extracted_text"),
                crawled_data.get("url"),
            )
        )
        
        industry = BusinessExtractor.extract_industry(
            crawled_data.get("extracted_text")
        )
        
        description = BusinessExtractor.extract_description(
            crawled_data.get("extracted_text")
        )
        
        location = BusinessExtractor.extract_location(
            crawled_data.get("extracted_text")
        )
        
        structured_url = structured_entity.get("url") if structured_entity else None
        if isinstance(structured_url, str):
            parsed_url = urlparse(structured_url)
            if parsed_url.scheme not in {"http", "https"} or not parsed_url.netloc:
                structured_url = None
        else:
            structured_url = None
        website = BusinessExtractor.extract_website(
            structured_url or crawled_data.get("url")
        )
        
        social_links = BusinessExtractor.extract_social_links(business_info)
        
        services = BusinessExtractor.extract_services(crawled_data.get("extracted_text"))
        
        return {
            "business_name": business_name,
            "description": description,
            "industry": industry,
            "country": location["country"],
            "city": location["city"],
            "address": location["address"],
            "website": website,
            "linkedin_url": social_links["linkedin"],
            "twitter_url": social_links["twitter"],
            "facebook_url": social_links["facebook"],
            "instagram_url": social_links["instagram"],
            "services": services,
        }
