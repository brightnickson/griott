"""
URL Validator with SSRF Protection
"""
import re
import ipaddress
import socket
from urllib.parse import urlparse
from typing import Optional, List
from app.core.config import settings


class URLValidator:
    """Validates URLs and protects against SSRF attacks"""
    
    # Blocked IP ranges (SSRF protection)
    BLOCKED_RANGES = [
        ipaddress.ip_network("127.0.0.0/8"),      # Loopback
        ipaddress.ip_network("10.0.0.0/8"),       # Private Class A
        ipaddress.ip_network("172.16.0.0/12"),    # Private Class B
        ipaddress.ip_network("192.168.0.0/16"),   # Private Class C
        ipaddress.ip_network("169.254.169.254/32"),  # Cloud metadata (AWS)
        ipaddress.ip_network("169.254.0.0/16"),     # Link-local
        ipaddress.ip_network("::1/128"),              # IPv6 loopback
        ipaddress.ip_network("fc00::/7"),             # IPv6 private
        ipaddress.ip_network("fe80::/10"),            # IPv6 link-local
    ]
    
    # Allowed schemes
    ALLOWED_SCHEMES = {"http", "https"}
    
    # Blocked domains
    BLOCKED_DOMAINS = {
        "localhost",
        "metadata.google.internal",
        "169.254.169.254",
    }
    
    @staticmethod
    def is_valid_url(url: str) -> tuple[bool, Optional[str]]:
        """
        Validate a URL and check for SSRF vulnerabilities
        
        Args:
            url: URL to validate
            
        Returns:
            (is_valid, error_message)
        """
        try:
            parsed = urlparse(url)
            
            # Check scheme
            if parsed.scheme not in URLValidator.ALLOWED_SCHEMES:
                return False, f"Invalid scheme: {parsed.scheme}"
            
            # Check if netloc is present
            if not parsed.netloc:
                return False, "Missing hostname"
            
            # Check for blocked domains
            hostname = parsed.hostname or ""
            if hostname in URLValidator.BLOCKED_DOMAINS:
                return False, f"Blocked domain: {hostname}"
            
            # Check for IP address in hostname
            try:
                ip = ipaddress.ip_address(hostname)
                
                # Check if IP is in blocked ranges
                for blocked_range in URLValidator.BLOCKED_RANGES:
                    if ip in blocked_range:
                        return False, f"Blocked IP address: {ip}"
            except ValueError:
                # Not an IP address, resolve it and block private destinations.
                try:
                    for family, _, _, _, sockaddr in socket.getaddrinfo(hostname, None):
                        resolved_ip = ipaddress.ip_address(sockaddr[0])
                        for blocked_range in URLValidator.BLOCKED_RANGES:
                            if resolved_ip in blocked_range:
                                return False, f"Blocked IP address: {resolved_ip}"
                except socket.gaierror:
                    pass
            
            # Check for private IP in hostname via DNS rebinding protection
            # This is a basic check; in production, you'd want actual DNS resolution
            if re.match(r'^https?://(?:10\.|172\.(1[6-9]|2[0-9]|3[0-1])\.|192\.168\.)', url):
                return False, "Potential private IP address in URL"
            
            # Check for cloud metadata endpoints
            if "metadata" in hostname.lower():
                return False, "Potential cloud metadata endpoint"
            
            return True, None
            
        except Exception as e:
            return False, f"URL parsing error: {str(e)}"
    
    @staticmethod
    def normalize_url(url: str) -> str:
        """
        Normalize a URL
        
        Args:
            url: URL to normalize
            
        Returns:
            Normalized URL
        """
        parsed = urlparse(url)
        
        # Ensure scheme is present
        if not parsed.scheme:
            url = "http://" + url
            parsed = urlparse(url)
        
        # Remove fragment
        url = parsed._replace(fragment="").geturl()
        
        # Remove trailing slash for consistency
        if url.endswith("/"):
            url = url[:-1]
        
        return url
    
    @staticmethod
    def extract_domain(url: str) -> Optional[str]:
        """
        Extract domain from URL
        
        Args:
            url: URL to extract domain from
            
        Returns:
            Domain or None if invalid
        """
        try:
            parsed = urlparse(url)
            return parsed.hostname
        except Exception:
            return None
    
    @staticmethod
    def is_same_domain(url1: str, url2: str) -> bool:
        """
        Check if two URLs belong to the same domain
        
        Args:
            url1: First URL
            url2: Second URL
            
        Returns:
            True if same domain
        """
        domain1 = URLValidator.extract_domain(url1)
        domain2 = URLValidator.extract_domain(url2)
        
        if not domain1 or not domain2:
            return False
        
        return domain1 == domain2
    
    @staticmethod
    def validate_and_normalize(url: str) -> tuple[bool, Optional[str], Optional[str]]:
        """
        Validate and normalize a URL
        
        Args:
            url: URL to validate and normalize
            
        Returns:
            (is_valid, error_message, normalized_url)
        """
        is_valid, error = URLValidator.is_valid_url(url)
        if not is_valid:
            return False, error, None
        
        normalized = URLValidator.normalize_url(url)
        return True, None, normalized
