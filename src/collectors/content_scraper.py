"""Scrapes HTML content from blog URLs."""

from pathlib import Path
from typing import Optional

import httpx
from src.utils.logger import get_logger
from src.utils.retry_handler import with_retry

logger = get_logger(__name__)


class ContentScraper:
    """Fetches raw HTML from blog URLs and saves to raw/scraped-content."""

    def __init__(
        self,
        output_dir: Optional[Path] = None,
        timeout: float = 30.0,
        user_agent: str = "MaliciousExtensionIdentifier/1.0 (Security Research)",
    ):
        project_root = Path(__file__).resolve().parents[2]
        self.output_dir = output_dir or project_root / "data" / "raw" / "scraped-content"
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.timeout = timeout
        self.user_agent = user_agent

    @with_retry(max_attempts=3, base_delay=2.0, exceptions=(httpx.HTTPError,))
    async def fetch(self, url: str) -> str:
        """Fetch HTML content from URL."""
        async with httpx.AsyncClient(
            timeout=self.timeout,
            headers={"User-Agent": self.user_agent},
            follow_redirects=True,
        ) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            return resp.text

    def _safe_filename(self, url: str) -> str:
        """Generate a safe filename from URL."""
        import hashlib
        h = hashlib.sha256(url.encode()).hexdigest()[:16]
        return f"{h}.html"

    async def scrape_and_save(self, url: str) -> Optional[Path]:
        """
        Fetch URL and save HTML to output_dir.
        Returns path to saved file or None on failure.
        """
        try:
            html = await self.fetch(url)
            path = self.output_dir / self._safe_filename(url)
            path.write_text(html, encoding="utf-8")
            logger.info("Scraped %s -> %s", url, path.name)
            return path
        except Exception as e:
            logger.exception("Failed to scrape %s: %s", url, e)
            return None
