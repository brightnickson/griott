"""
HTTP Client with retry logic
"""
import httpx
from typing import Optional, Dict, Any
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from app.core.config import settings


class HTTPClient:
    """HTTP client with retry logic and configuration"""
    
    def __init__(
        self,
        timeout: int = None,
        max_retries: int = None,
        user_agent: str = None
    ):
        self.timeout = timeout or settings.CRAWLER_REQUEST_TIMEOUT
        self.max_retries = max_retries or settings.CRAWLER_MAX_RETRIES
        self.user_agent = user_agent or settings.CRAWLER_USER_AGENT
        
        # Configure headers
        self.headers = {
            "User-Agent": self.user_agent,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
            "Accept-Encoding": "gzip, deflate",
            "Connection": "keep-alive",
        }
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((httpx.TimeoutException, httpx.ConnectError)),
    )
    async def get(
        self,
        url: str,
        headers: Optional[Dict[str, str]] = None,
        follow_redirects: bool = True,
        timeout: Optional[int] = None
    ) -> httpx.Response:
        """
        Perform HTTP GET request with retry logic
        
        Args:
            url: URL to fetch
            headers: Additional headers
            follow_redirects: Whether to follow redirects
            timeout: Request timeout override
            
        Returns:
            HTTP response
        """
        request_headers = {**self.headers}
        if headers:
            request_headers.update(headers)
        
        request_timeout = timeout or self.timeout
        
        async with httpx.AsyncClient(timeout=request_timeout) as client:
            response = await client.get(
                url,
                headers=request_headers,
                follow_redirects=follow_redirects,
            )
            response.raise_for_status()
            return response
    
    async def get_with_retry(
        self,
        url: str,
        headers: Optional[Dict[str, str]] = None,
        follow_redirects: bool = True,
        timeout: Optional[int] = None
    ) -> Optional[httpx.Response]:
        """
        Perform HTTP GET with manual retry logic for more control
        
        Args:
            url: URL to fetch
            headers: Additional headers
            follow_redirects: Whether to follow redirects
            timeout: Request timeout override
            
        Returns:
            HTTP response or None if all retries failed
        """
        last_error = None
        
        for attempt in range(self.max_retries):
            try:
                return await self.get(url, headers, follow_redirects, timeout)
            except httpx.HTTPStatusError as e:
                # Don't retry on 4xx errors (except 429)
                if 400 <= e.response.status_code < 500 and e.response.status_code != 429:
                    raise
                last_error = e
            except (httpx.TimeoutException, httpx.ConnectError) as e:
                last_error = e
            except Exception as e:
                last_error = e
        
        # All retries failed
        if last_error:
            raise last_error
        
        return None
    
    async def head(
        self,
        url: str,
        headers: Optional[Dict[str, str]] = None,
        timeout: Optional[int] = None
    ) -> httpx.Response:
        """
        Perform HTTP HEAD request
        
        Args:
            url: URL to fetch
            headers: Additional headers
            timeout: Request timeout override
            
        Returns:
            HTTP response
        """
        request_headers = {**self.headers}
        if headers:
            request_headers.update(headers)
        
        request_timeout = timeout or self.timeout
        
        async with httpx.AsyncClient(timeout=request_timeout) as client:
            response = await client.head(
                url,
                headers=request_headers,
                follow_redirects=True,
            )
            response.raise_for_status()
            return response
    
    async def get_content_type(self, url: str) -> Optional[str]:
        """
        Get content type of a URL without downloading full content
        
        Args:
            url: URL to check
            
        Returns:
            Content type or None
        """
        try:
            response = await self.head(url)
            content_type = response.headers.get("content-type", "")
            return content_type.split(";")[0].strip()
        except Exception:
            return None
    
    async def is_html(self, url: str) -> bool:
        """Check if URL returns HTML content"""
        content_type = await self.get_content_type(url)
        return content_type and "text/html" in content_type.lower()
    
    async def is_pdf(self, url: str) -> bool:
        """Check if URL returns PDF content"""
        content_type = await self.get_content_type(url)
        return content_type and "application/pdf" in content_type.lower()
