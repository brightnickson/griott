"""
Contact Information Extractor
"""
from typing import List, Optional, Dict, Any
import re


class ContactExtractor:
    """Extract contact information from crawled content"""
    
    # Email patterns
    EMAIL_PATTERN = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
    
    # Phone patterns (international and local formats)
    PHONE_PATTERNS = [
        r'\+?\d{1,3}[-.\s]?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}',  # International
        r'\+?\d{1,3}[-.\s]?\d{3}[-.\s]?\d{3}[-.\s]?\d{4}',  # Simple international
        r'\(\d{3}\)[-.\s]?\d{3}[-.\s]?\d{4}',  # US format
        r'\d{3}[-.\s]?\d{3}[-.\s]?\d{4}',  # Simple format
        r'\+233\d{9}',  # Ghana format
        r'\+1\d{10}',  # US/Canada format
        r'\+44\d{10}',  # UK format
    ]
    
    @staticmethod
    def extract_emails(text: Optional[str]) -> List[str]:
        """Extract email addresses from text"""
        if not text:
            return []
        
        emails = re.findall(ContactExtractor.EMAIL_PATTERN, text)
        
        # Filter common false positives
        filtered_emails = []
        false_positives = ["example.com", "test.com", "noreply", "no-reply"]
        
        for email in emails:
            if not any(fp in email.lower() for fp in false_positives):
                filtered_emails.append(email.lower())
        
        # Remove duplicates while preserving order
        seen = set()
        unique_emails = []
        for email in filtered_emails:
            if email not in seen:
                seen.add(email)
                unique_emails.append(email)
        
        return unique_emails
    
    @staticmethod
    def extract_phones(text: Optional[str]) -> List[str]:
        """Extract phone numbers from text"""
        if not text:
            return []
        
        phones = []
        
        for pattern in ContactExtractor.PHONE_PATTERNS:
            matches = re.findall(pattern, text)
            phones.extend(matches)
        
        # Clean up phone numbers
        cleaned_phones = []
        for phone in phones:
            # Remove common separators
            cleaned = re.sub(r'[-.\s()]', '', phone)
            # Ensure it looks like a phone number
            if len(cleaned) >= 10 and cleaned.isdigit():
                cleaned_phones.append(cleaned)
        
        # Remove duplicates
        seen = set()
        unique_phones = []
        for phone in cleaned_phones:
            if phone not in seen:
                seen.add(phone)
                unique_phones.append(phone)
        
        return unique_phones
    
    @staticmethod
    def classify_email(email: str) -> str:
        """Classify email type (general, sales, support, etc.)"""
        email_lower = email.lower()
        
        prefixes = {
            "sales": ["sales", "info", "business"],
            "support": ["support", "help", "assist"],
            "technical": ["tech", "technical", "dev"],
            "hr": ["hr", "human", "recruit"],
            "finance": ["finance", "billing", "accounts"],
            "marketing": ["marketing", "promo"],
        }
        
        for contact_type, keywords in prefixes.items():
            if any(kw in email_lower for kw in keywords):
                return contact_type
        
        return "general"
    
    @staticmethod
    def extract_from_crawled_data(crawled_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Extract contact information from crawled data
        
        Args:
            crawled_data: Data returned by crawler
            
        Returns:
            List of contact dictionaries
        """
        text = crawled_data.get("extracted_text", "")
        business_info = crawled_data.get("business_info", {})
        
        # Extract emails
        emails = ContactExtractor.extract_emails(text)
        
        # Extract phones
        phones = ContactExtractor.extract_phones(text)
        
        # Build contact list
        contacts = []
        
        for email in emails:
            contacts.append({
                "contact_type": "email",
                "contact_value": email,
                "contact_label": ContactExtractor.classify_email(email),
                "is_primary": len(contacts) == 0,  # First email is primary
            })
        
        for phone in phones:
            contacts.append({
                "contact_type": "phone",
                "contact_value": phone,
                "contact_label": "general",
                "is_primary": len([c for c in contacts if c["contact_type"] == "phone"]) == 0,
            })
        
        return contacts
    
    @staticmethod
    def extract_from_html_parser(business_info: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract contacts from HTML parser business info"""
        contacts = []
        
        emails = business_info.get("emails", [])
        phones = business_info.get("phones", [])
        
        for email in emails:
            contacts.append({
                "contact_type": "email",
                "contact_value": email,
                "contact_label": ContactExtractor.classify_email(email),
                "is_primary": len(contacts) == 0,
            })
        
        for phone in phones:
            contacts.append({
                "contact_type": "phone",
                "contact_value": phone,
                "contact_label": "general",
                "is_primary": len([c for c in contacts if c["contact_type"] == "phone"]) == 0,
            })
        
        return contacts
