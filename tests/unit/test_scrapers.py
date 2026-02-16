"""Unit tests for scrapers and collectors."""

import pytest
from pathlib import Path

from src.collectors.blog_collector import BlogCollector
from src.collectors.ai_agent_scraper import AIAgentScraper


def test_blog_collector_read_sources():
    project_root = Path(__file__).resolve().parents[2]
    collector = BlogCollector(
        sources_path=project_root / "config" / "blog-sources.txt",
    )
    urls = collector.read_sources()
    assert isinstance(urls, list)


def test_ai_agent_parse_extraction():
    scraper = AIAgentScraper()
    ext_id = "a" * 32
    raw = f'{{"extensions":[{{"name":"Test","extension_id":"{ext_id}","extension_id_type":"chrome_32char"}}]}}'
    mentions = scraper.parse_extraction(raw)
    assert len(mentions) == 1
    assert mentions[0].name == "Test"
    assert mentions[0].extension_id == ext_id
