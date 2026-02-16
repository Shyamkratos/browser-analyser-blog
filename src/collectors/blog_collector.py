"""Collects blog URLs from config and external sources."""

from pathlib import Path
from typing import Iterator, Optional

from src.utils.logger import get_logger

logger = get_logger(__name__)


class BlogCollector:
    """Collects and yields blog URLs from config and raw data files."""

    def __init__(
        self,
        sources_path: Optional[Path] = None,
        raw_urls_path: Optional[Path] = None,
    ):
        project_root = Path(__file__).resolve().parents[2]
        self.sources_path = sources_path or project_root / "config" / "blog-sources.txt"
        self.raw_urls_path = raw_urls_path or project_root / "data" / "raw" / "blog-urls.txt"

    def read_sources(self) -> list[str]:
        """Read URLs from blog-sources.txt (skip comments and empty lines)."""
        urls: list[str] = []
        if not self.sources_path.exists():
            logger.warning("Blog sources file not found: %s", self.sources_path)
            return urls
        with open(self.sources_path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#"):
                    urls.append(line)
        return urls

    def read_collected_urls(self) -> list[str]:
        """Read previously collected URLs from data/raw/blog-urls.txt."""
        urls: list[str] = []
        if not self.raw_urls_path.exists():
            return urls
        with open(self.raw_urls_path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#"):
                    urls.append(line)
        return urls

    def add_urls(self, new_urls: list[str]) -> None:
        """Append new URLs to raw blog-urls.txt (deduplicated)."""
        existing = set(self.read_collected_urls())
        to_add = [u for u in new_urls if u not in existing]
        if not to_add:
            return
        self.raw_urls_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.raw_urls_path, "a", encoding="utf-8") as f:
            for u in to_add:
                f.write(u + "\n")
        logger.info("Added %s new blog URLs", len(to_add))

    def all_urls(self) -> Iterator[str]:
        """Yield all unique URLs from sources and collected."""
        seen = set()
        for u in self.read_sources() + self.read_collected_urls():
            if u not in seen:
                seen.add(u)
                yield u
