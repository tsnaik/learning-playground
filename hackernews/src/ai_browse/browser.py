"""Browser automation abstraction layer.

This module provides a clean interface for browser automation that can be
easily swapped with different implementations (Playwright, Selenium, etc.).
"""

from abc import ABC, abstractmethod
from typing import Optional
from playwright.sync_api import sync_playwright, Browser, Page
import trafilatura


class BrowserInterface(ABC):
    """Abstract interface for browser automation."""

    @abstractmethod
    def navigate(self, url: str) -> str:
        """Navigate to URL and return page HTML content.
        
        Args:
            url: The URL to navigate to
            
        Returns:
            HTML content of the page
        """
        pass

    @abstractmethod
    def extract_article_text(self, url: str, max_length: int = 5000) -> Optional[str]:
        """Navigate to URL and extract the main article text content.
        
        Args:
            url: The URL to navigate to
            max_length: Maximum length of text to extract
            
        Returns:
            Extracted text content, or None if extraction fails
        """
        pass

    @abstractmethod
    def close(self) -> None:
        """Close the browser and clean up resources."""
        pass

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()


class PlaywrightBrowser(BrowserInterface):
    """Playwright implementation of browser interface."""

    def __init__(self, headless: bool = True, browser_type: str = "chromium"):
        """Initialize Playwright browser.
        
        Args:
            headless: Whether to run browser in headless mode
            browser_type: Browser type to use (chromium, firefox, webkit)
        """
        self.headless = headless
        self.browser_type = browser_type
        self._playwright = None
        self._browser: Optional[Browser] = None
        self._page: Optional[Page] = None
        self._setup()

    def _setup(self) -> None:
        """Set up Playwright browser instance."""
        self._playwright = sync_playwright().start()
        
        if self.browser_type == "chromium":
            self._browser = self._playwright.chromium.launch(headless=self.headless)
        elif self.browser_type == "firefox":
            self._browser = self._playwright.firefox.launch(headless=self.headless)
        elif self.browser_type == "webkit":
            self._browser = self._playwright.webkit.launch(headless=self.headless)
        else:
            raise ValueError(f"Unsupported browser type: {self.browser_type}")
        
        self._page = self._browser.new_page()

    def navigate(self, url: str) -> str:
        """Navigate to URL and return HTML content.
        
        Args:
            url: The URL to navigate to
            
        Returns:
            HTML content of the page
        """
        if not self._page:
            raise RuntimeError("Browser not initialized")
        
        self._page.goto(url, wait_until="domcontentloaded")
        return self._page.content()

    def extract_article_text(self, url: str, max_length: int = 5000) -> Optional[str]:
        """Navigate to URL and extract the main article text content.
        
        Uses trafilatura for intelligent content extraction that works across
        most websites without needing site-specific selectors.
        
        Args:
            url: The URL to navigate to
            max_length: Maximum length of text to extract (default: 5000 chars)
            
        Returns:
            Extracted text content, or None if extraction fails
        """
        if not self._page:
            raise RuntimeError("Browser not initialized")
        
        try:
            self._page.goto(url, wait_until="domcontentloaded", timeout=10000)
            
            # Get the HTML content
            html = self._page.content()
            
            # Use trafilatura for intelligent content extraction
            # It uses ML-based heuristics to identify main content
            text = trafilatura.extract(
                html,
                include_comments=False,
                include_tables=False,
                no_fallback=False,  # Use fallback extraction if main method fails
            )
            
            if not text:
                return None
            
            # Clean up and limit length
            text = text.strip()
            if len(text) > max_length:
                text = text[:max_length] + "..."
            
            return text
            
        except Exception as e:
            print(f"Warning: Failed to extract text from {url}: {e}")
            return None

    def close(self) -> None:
        """Close browser and clean up resources."""
        if self._page:
            self._page.close()
        if self._browser:
            self._browser.close()
        if self._playwright:
            self._playwright.stop()


def create_browser(
    browser_type: str = "playwright",
    headless: bool = True,
    **kwargs
) -> BrowserInterface:
    """Factory function to create browser instances.
    
    This allows easy swapping of browser implementations.
    
    Args:
        browser_type: Type of browser to create (currently only 'playwright')
        headless: Whether to run in headless mode
        **kwargs: Additional browser-specific arguments
        
    Returns:
        BrowserInterface implementation
        
    Example:
        >>> with create_browser() as browser:
        ...     html = browser.navigate("https://news.ycombinator.com")
        ...     print(len(html))
    """
    if browser_type == "playwright":
        return PlaywrightBrowser(headless=headless, **kwargs)
    else:
        raise ValueError(f"Unsupported browser type: {browser_type}")
