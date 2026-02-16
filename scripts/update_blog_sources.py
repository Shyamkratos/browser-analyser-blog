#!/usr/bin/env python3
"""Update blog URLs from config and optionally add new URLs."""

import sys
from pathlib import Path

project_root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(project_root))

from src.collectors.blog_collector import BlogCollector


def main():
    collector = BlogCollector()
    sources = collector.read_sources()
    collector.add_urls(sources)  # Ensures all source URLs are in raw blog-urls
    print(f"Blog URLs: {len(list(collector.all_urls()))} total")
    for url in list(collector.all_urls())[:20]:
        print(f"  {url}")
    if len(list(collector.all_urls())) > 20:
        print("  ...")


if __name__ == "__main__":
    main()
