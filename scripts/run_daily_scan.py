#!/usr/bin/env python3
"""Run daily scan: collect URLs -> scrape -> AI extract -> match -> verify (placeholder)."""

import asyncio
import sys
from pathlib import Path
from datetime import datetime
import uuid

project_root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(project_root))

from src.collectors.blog_collector import BlogCollector
from src.collectors.content_scraper import ContentScraper
from src.collectors.ai_agent_scraper import AIAgentScraper
from src.database.db_manager import DBManager
from src.database.models import ScanReport
from src.utils.logger import get_logger

logger = get_logger(__name__)


async def run():
    scan_id = str(uuid.uuid4())[:8]
    report = ScanReport(
        scan_id=scan_id,
        started_at=datetime.utcnow(),
        urls_scanned=0,
        extensions_found=0,
        extensions_matched=0,
        extensions_verified=0,
    )
    collector = BlogCollector()
    scraper = ContentScraper()
    ai_scraper = AIAgentScraper()
    db = DBManager()
    urls = list(collector.all_urls())
    if not urls:
        logger.warning("No blog URLs configured. Add URLs to config/blog-sources.txt or data/raw/blog-urls.txt")
        report.finished_at = datetime.utcnow()
        db.save_scan_report(report)
        return
    for url in urls[:10]:  # Limit for demo
        try:
            path = await scraper.scrape_and_save(url)
            if path and path.exists():
                report.urls_scanned += 1
                html = path.read_text(encoding="utf-8")
                mentions = await ai_scraper.extract_from_html(html, source_url=url)
                report.extensions_found += len(mentions)
                if mentions:
                    db.save_extension_mentions(mentions)
        except Exception as e:
            report.errors.append(f"{url}: {e}")
    report.finished_at = datetime.utcnow()
    db.save_scan_report(report)
    logger.info("Scan %s finished: urls=%s extensions_found=%s", scan_id, report.urls_scanned, report.extensions_found)


def main():
    asyncio.run(run())


if __name__ == "__main__":
    main()
