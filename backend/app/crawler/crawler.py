"""
Crawl Orchestration - Main crawler that coordinates all crawling components
"""
from typing import Optional, Dict, Any, List
from urllib.parse import urljoin
import hashlib
import asyncio

from app.crawler.url_validator import URLValidator
from app.crawler.http_client import HTTPClient
from app.crawler.html_parser import HTMLParser
from app.crawler.pdf_extractor import PDFExtractor
from app.crawler.robots_checker import RobotsChecker
from app.crawler.js_renderer import JSRenderer
from app.core.config import settings


class Crawler:
    """Main crawler that orchestrates web crawling"""
    
    def __init__(self):
        self.url_validator = URLValidator()
        self.http_client = HTTPClient()
        self.robots_checker = RobotsChecker(user_agent=settings.CRAWLER_USER_AGENT)
        self.pdf_extractor = PDFExtractor()
    
    async def crawl_url(
        self,
        url: str,
        use_js_renderer: bool = False,
        respect_robots: bool = True
    ) -> Dict[str, Any]:
        """
        Crawl a single URL and extract content
        
        Args:
            url: URL to crawl
            use_js_renderer: Whether to use Playwright for JS rendering
            respect_robots: Whether to respect robots.txt
            
        Returns:
            Dictionary with crawled content
        """
        # Validate URL
        is_valid, error, normalized_url = self.url_validator.validate_and_normalize(url)
        if not is_valid:
            return {"error": error, "url": url}
        
        url = normalized_url
        
        # Check robots.txt
        if respect_robots:
            can_fetch = await self.robots_checker.can_fetch(url)
            if not can_fetch:
                return {"error": "Blocked by robots.txt", "url": url}
        
        # Determine content type
        content_type = await self.http_client.get_content_type(url)
        
        try:
            # Handle PDF
            if content_type and "application/pdf" in content_type:
                return await self._crawl_pdf(url)
            
            # Handle HTML (with or without JS rendering)
            if use_js_renderer:
                return await self._crawl_html_with_js(url)
            else:
                return await self._crawl_html(url)
        
        except Exception as e:
            return {"error": str(e), "url": url}
    
    async def _crawl_html(self, url: str) -> Dict[str, Any]:
        """Crawl HTML page without JS rendering"""
        response = await self.http_client.get(url)
        html_content = response.text
        
        # Parse HTML
        parser = HTMLParser(html_content, base_url=url)
        business_info = parser.extract_business_info()
        
        # Calculate content hash
        content_hash = hashlib.sha256(html_content.encode()).hexdigest()
        
        return {
            "url": url,
            "content_type": "html",
            "raw_content": html_content,
            "extracted_text": parser.get_text(),
            "title": parser.get_title(),
            "business_info": business_info,
            "content_hash": content_hash,
            "file_size_bytes": len(html_content),
        }
    
    async def _crawl_html_with_js(self, url: str) -> Dict[str, Any]:
        """Crawl HTML page with JS rendering"""
        async with JSRenderer(headless=True) as renderer:
            content = await renderer.render_page(url)
        
        # Parse rendered HTML
        parser = HTMLParser(content["html"], base_url=url)
        business_info = parser.extract_business_info()
        
        # Calculate content hash
        content_hash = hashlib.sha256(content["html"].encode()).hexdigest()
        
        return {
            "url": url,
            "content_type": "html",
            "raw_content": content["html"],
            "extracted_text": content["text"],
            "title": content["title"],
            "business_info": business_info,
            "content_hash": content_hash,
            "file_size_bytes": len(content["html"]),
            "js_rendered": True,
        }
    
    async def _crawl_pdf(self, url: str) -> Dict[str, Any]:
        """Crawl PDF document"""
        response = await self.http_client.get(url)
        pdf_bytes = response.content
        
        # Extract text
        text = self.pdf_extractor.extract_text(pdf_bytes)
        
        # Extract metadata
        metadata = self.pdf_extractor.extract_metadata(pdf_bytes)
        
        # Extract contacts
        emails = self.pdf_extractor.extract_emails(text)
        phones = self.pdf_extractor.extract_phone_numbers(text)
        
        # Calculate content hash
        content_hash = hashlib.sha256(pdf_bytes).hexdigest()
        
        return {
            "url": url,
            "content_type": "pdf",
            "raw_content": None,  # Don't store raw PDF in DB
            "extracted_text": text,
            "title": metadata.get("title"),
            "metadata": metadata,
            "emails": emails,
            "phones": phones,
            "content_hash": content_hash,
            "file_size_bytes": len(pdf_bytes),
        }
    
    async def crawl_multiple(
        self,
        urls: List[str],
        use_js_renderer: bool = False,
        respect_robots: bool = True,
        max_concurrent: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Crawl multiple URLs concurrently
        
        Args:
            urls: List of URLs to crawl
            use_js_renderer: Whether to use JS rendering
            respect_robots: Whether to respect robots.txt
            max_concurrent: Maximum concurrent crawls
            
        Returns:
            List of crawl results
        """
        results = []
        
        # Process in batches to limit concurrency
        for i in range(0, len(urls), max_concurrent):
            batch = urls[i:i + max_concurrent]
            batch_results = await asyncio.gather(
                *[self.crawl_url(url, use_js_renderer, respect_robots) for url in batch],
                return_exceptions=True
            )
            
            for result in batch_results:
                if isinstance(result, Exception):
                    results.append({"error": str(result)})
                else:
                    results.append(result)
        
        return results
