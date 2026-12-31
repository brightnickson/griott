"""
HTML Parser with BeautifulSoup
"""
from bs4 import BeautifulSoup
from typing import Optional, List, Dict, Any
from urllib.parse import urljoin, urlparse
import re


class HTMLParser:
    """Parse HTML content and extract information"""
    
    def __init__(self, html_content: str, base_url: str = None):
        self.soup = BeautifulSoup(html_content, "lxml")
        self.base_url = base_url
    
    def get_text(self) -> str:
        """Extract plain text from HTML"""
        # Remove script and style elements
        for script in self.soup(["script", "style"]):
            script.decompose()
        
        text = self.soup.get_text(separator=" ", strip=True)
        # Clean up whitespace
        text = re.sub(r'\s+', ' ', text)
        return text
    
    def get_title(self) -> Optional[str]:
        """Extract page title"""
        title_tag = self.soup.find("title")
        return title_tag.get_text(strip=True) if title_tag else None
    
    def get_meta_description(self) -> Optional[str]:
        """Extract meta description"""
        meta = self.soup.find("meta", attrs={"name": "description"})
        return meta.get("content") if meta else None
    
    def get_meta_keywords(self) -> Optional[str]:
        """Extract meta keywords"""
        meta = self.soup.find("meta", attrs={"name": "keywords"})
        return meta.get("content") if meta else None
    
    def get_links(self, internal_only: bool = False) -> List[Dict[str, str]]:
        """
        Extract all links from the page
        
        Args:
            internal_only: Only return internal links (same domain)
            
        Returns:
            List of dicts with 'url' and 'text' keys
        """
        links = []
        
        for a_tag in self.soup.find_all("a", href=True):
            href = a_tag["href"]
            text = a_tag.get_text(strip=True)
            
            # Resolve relative URLs
            if self.base_url:
                href = urljoin(self.base_url, href)
            
            # Filter internal links if requested
            if internal_only and self.base_url:
                if not self._is_same_domain(href, self.base_url):
                    continue
            
            links.append({"url": href, "text": text})
        
        return links
    
    def _is_same_domain(self, url1: str, url2: str) -> bool:
        """Check if two URLs are from the same domain"""
        domain1 = urlparse(url1).hostname
        domain2 = urlparse(url2).hostname
        return domain1 == domain2
    
    def get_images(self) -> List[str]:
        """Extract all image URLs"""
        images = []
        
        for img in self.soup.find_all("img", src=True):
            src = img["src"]
            if self.base_url:
                src = urljoin(self.base_url, src)
            images.append(src)
        
        return images
    
    def get_headings(self) -> Dict[str, List[str]]:
        """Extract all headings (h1-h6)"""
        headings = {
            "h1": [],
            "h2": [],
            "h3": [],
            "h4": [],
            "h5": [],
            "h6": [],
        }
        
        for level in headings:
            for tag in self.soup.find_all(level):
                headings[level].append(tag.get_text(strip=True))
        
        return headings
    
    def get_emails(self) -> List[str]:
        """Extract email addresses from text"""
        text = self.get_text()
        email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
        emails = re.findall(email_pattern, text)
        return list(set(emails))  # Remove duplicates
    
    def get_phone_numbers(self) -> List[str]:
        """Extract phone numbers from text"""
        text = self.get_text()
        # Match various phone number formats
        phone_patterns = [
            r'\+?[\d\s-]{10,}',  # International format
            r'\(\d{3}\)[\s-]?\d{3}[\s-]?\d{4}',  # US format
            r'\d{3}[\s-]?\d{3}[\s-]?\d{4}',  # Simple format
        ]
        
        phones = []
        for pattern in phone_patterns:
            phones.extend(re.findall(pattern, text))
        
        return list(set(phones))  # Remove duplicates
    
    def get_structured_data(self) -> List[Dict[str, Any]]:
        """Extract JSON-LD structured data"""
        structured_data = []
        
        for script in self.soup.find_all("script", type="application/ld+json"):
            try:
                import json
                data = json.loads(script.string)
                structured_data.append(data)
            except (json.JSONDecodeError, AttributeError):
                pass
        
        return structured_data
    
    def get_social_links(self) -> Dict[str, Optional[str]]:
        """Extract social media links"""
        social_patterns = {
            "linkedin": r"linkedin\.com",
            "twitter": r"twitter\.com|x\.com",
            "facebook": r"facebook\.com",
            "instagram": r"instagram\.com",
            "youtube": r"youtube\.com",
        }
        
        social_links = {platform: None for platform in social_patterns}
        
        for a_tag in self.soup.find_all("a", href=True):
            href = a_tag["href"]
            
            for platform, pattern in social_patterns.items():
                if re.search(pattern, href, re.IGNORECASE):
                    if not social_links[platform]:  # Take first match
                        social_links[platform] = href
        
        return social_links
    
    def get_address(self) -> Optional[str]:
        """Extract address information"""
        # Look for common address patterns
        address_selectors = [
            "address",
            "[itemtype*='PostalAddress']",
            ".address",
            "#address",
        ]
        
        for selector in address_selectors:
            element = self.soup.select_one(selector)
            if element:
                return element.get_text(strip=True)
        
        return None
    
    def extract_business_info(self) -> Dict[str, Any]:
        """
        Extract business information from HTML
        
        Returns:
            Dictionary with extracted business information
        """
        return {
            "title": self.get_title(),
            "description": self.get_meta_description(),
            "keywords": self.get_meta_keywords(),
            "text": self.get_text(),
            "headings": self.get_headings(),
            "emails": self.get_emails(),
            "phones": self.get_phone_numbers(),
            "social_links": self.get_social_links(),
            "address": self.get_address(),
            "structured_data": self.get_structured_data(),
        }
