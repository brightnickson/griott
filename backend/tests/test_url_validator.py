"""
Tests for URL Validator with SSRF Protection
"""
import pytest
from app.crawler.url_validator import URLValidator


class TestURLValidator:
    """Test URL validation and SSRF protection"""

    def test_valid_http_url(self):
        """Test that valid HTTP URLs pass validation"""
        is_valid, error = URLValidator.is_valid_url("http://example.com")
        assert is_valid is True
        assert error is None

    def test_valid_https_url(self):
        """Test that valid HTTPS URLs pass validation"""
        is_valid, error = URLValidator.is_valid_url("https://example.com")
        assert is_valid is True
        assert error is None

    def test_invalid_scheme(self):
        """Test that non-HTTP/HTTPS schemes are rejected"""
        is_valid, error = URLValidator.is_valid_url("ftp://example.com")
        assert is_valid is False
        assert "Invalid scheme" in error

    def test_missing_hostname(self):
        """Test that URLs without hostname are rejected"""
        is_valid, error = URLValidator.is_valid_url("http://")
        assert is_valid is False
        assert "Missing hostname" in error

    def test_blocked_localhost(self):
        """Test that localhost is blocked"""
        is_valid, error = URLValidator.is_valid_url("http://localhost:8000")
        assert is_valid is False
        assert "Blocked domain" in error

    def test_blocked_metadata_google_internal(self):
        """Test that metadata.google.internal is blocked"""
        is_valid, error = URLValidator.is_valid_url("http://metadata.google.internal")
        assert is_valid is False
        assert "Blocked domain" in error

    def test_blocked_loopback_ip(self):
        """Test that loopback IP addresses are blocked"""
        is_valid, error = URLValidator.is_valid_url("http://127.0.0.1")
        assert is_valid is False
        assert "Blocked IP address" in error

    def test_blocked_private_ip_class_a(self):
        """Test that private Class A IPs are blocked"""
        is_valid, error = URLValidator.is_valid_url("http://10.0.0.1")
        assert is_valid is False
        assert "Blocked IP address" in error

    def test_blocked_private_ip_class_b(self):
        """Test that private Class B IPs are blocked"""
        is_valid, error = URLValidator.is_valid_url("http://172.16.0.1")
        assert is_valid is False
        assert "Blocked IP address" in error

    def test_blocked_private_ip_class_c(self):
        """Test that private Class C IPs are blocked"""
        is_valid, error = URLValidator.is_valid_url("http://192.168.1.1")
        assert is_valid is False
        assert "Blocked IP address" in error

    def test_blocked_aws_metadata(self):
        """Test that AWS metadata endpoint is blocked"""
        is_valid, error = URLValidator.is_valid_url("http://169.254.169.254")
        assert is_valid is False
        # It's caught as a blocked domain in BLOCKED_DOMAINS
        assert "Blocked" in error

    def test_cloud_metadata_keyword(self):
        """Test that URLs containing 'metadata' in hostname are flagged"""
        is_valid, error = URLValidator.is_valid_url("http://metadata.example.com")
        assert is_valid is False
        assert "cloud metadata endpoint" in error.lower()

    def test_normalize_url_adds_scheme(self):
        """Test that scheme is added if missing"""
        normalized = URLValidator.normalize_url("example.com")
        assert normalized == "http://example.com"

    def test_normalize_url_removes_fragment(self):
        """Test that fragments are removed"""
        normalized = URLValidator.normalize_url("http://example.com#section")
        assert normalized == "http://example.com"

    def test_normalize_url_removes_trailing_slash(self):
        """Test that trailing slash is removed"""
        normalized = URLValidator.normalize_url("http://example.com/")
        assert normalized == "http://example.com"

    def test_extract_domain(self):
        """Test domain extraction"""
        domain = URLValidator.extract_domain("https://example.com/path")
        assert domain == "example.com"

    def test_extract_domain_invalid(self):
        """Test domain extraction with invalid URL"""
        domain = URLValidator.extract_domain("not a url")
        assert domain is None

    def test_is_same_domain(self):
        """Test same domain detection"""
        assert URLValidator.is_same_domain("http://example.com/path1", "https://example.com/path2") is True

    def test_is_same_domain_different(self):
        """Test different domain detection"""
        assert URLValidator.is_same_domain("http://example.com", "http://other.com") is False

    def test_validate_and_normalize_success(self):
        """Test successful validation and normalization"""
        is_valid, error, normalized = URLValidator.validate_and_normalize("http://example.com")
        assert is_valid is True
        assert error is None
        assert normalized == "http://example.com"

    def test_validate_and_normalize_failure(self):
        """Test validation failure"""
        is_valid, error, normalized = URLValidator.validate_and_normalize("http://localhost")
        assert is_valid is False
        assert error is not None
        assert normalized is None
