"""
JavaScript Renderer with Playwright
"""
from playwright.async_api import async_playwright, Browser, Page
from typing import Optional, Dict, Any
import asyncio


class JSRenderer:
    """Render JavaScript-heavy web pages using Playwright"""
    
    def __init__(self, headless: bool = True, timeout: int = 30000):
        self.headless = headless
        self.timeout = timeout
        self.browser: Optional[Browser] = None
    
    async def __aenter__(self):
        """Context manager entry"""
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(headless=self.headless)
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        if self.browser:
            await self.browser.close()
        await self.playwright.stop()
    
    async def render_page(
        self,
        url: str,
        wait_for_selector: Optional[str] = None,
        wait_time: int = 2000
    ) -> Dict[str, Any]:
        """
        Render a JavaScript-heavy page and extract content
        
        Args:
            url: URL to render
            wait_for_selector: CSS selector to wait for before extracting
            wait_time: Additional wait time in milliseconds
            
        Returns:
            Dictionary with page content
        """
        if not self.browser:
            raise RuntimeError("JSRenderer must be used as context manager")
        
        page = await self.browser.new_page()
        
        try:
            # Set viewport
            await page.set_viewport_size({"width": 1920, "height": 1080})
            
            # Navigate to page
            await page.goto(url, timeout=self.timeout, wait_until="networkidle")
            
            # Wait for specific selector if provided
            if wait_for_selector:
                await page.wait_for_selector(wait_for_selector, timeout=self.timeout)
            
            # Additional wait for dynamic content
            await asyncio.sleep(wait_time / 1000)
            
            # Extract content
            content = await page.content()
            title = await page.title()
            
            # Extract text
            text = await page.evaluate("() => document.body.innerText")
            
            return {
                "html": content,
                "text": text,
                "title": title,
                "url": page.url,
            }
        
        finally:
            await page.close()
    
    async def screenshot(
        self,
        url: str,
        path: Optional[str] = None
    ) -> bytes:
        """
        Take a screenshot of a page
        
        Args:
            url: URL to screenshot
            path: Optional path to save screenshot
            
        Returns:
            Screenshot as bytes
        """
        if not self.browser:
            raise RuntimeError("JSRenderer must be used as context manager")
        
        page = await self.browser.new_page()
        
        try:
            await page.goto(url, timeout=self.timeout, wait_until="networkidle")
            screenshot = await page.screenshot(full_page=True)
            
            if path:
                with open(path, "wb") as f:
                    f.write(screenshot)
            
            return screenshot
        
        finally:
            await page.close()
    
    async def execute_script(self, url: str, script: str) -> Any:
        """
        Execute JavaScript on a page
        
        Args:
            url: URL to load
            script: JavaScript code to execute
            
        Returns:
            Script result
        """
        if not self.browser:
            raise RuntimeError("JSRenderer must be used as context manager")
        
        page = await self.browser.new_page()
        
        try:
            await page.goto(url, timeout=self.timeout, wait_until="networkidle")
            result = await page.evaluate(script)
            return result
        
        finally:
            await page.close()
