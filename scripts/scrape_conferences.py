#!/usr/bin/env python3
"""
CLI: Scrape upcoming conferences for the next 12 months, save to output/.
No database - just JSON/CSV in output folder.
"""

import json
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path

import requests
from bs4 import BeautifulSoup

project_root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(project_root))

OUTPUT_DIR = project_root / "output"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
USER_AGENT = "ConferenceScraper/1.0 (Research)"
NEXT_YEAR_DAYS = 365


def parse_date(s):
    """Try to get (year, month, day) from string; return None if not parseable."""
    if not s or not isinstance(s, str):
        return None
    s = re.sub(r"\s+", " ", s.strip())
    # Common patterns: "Jan 15-17, 2026", "2026-01-15", "15 January 2026", "Jan 2026"
    for fmt in (
        "%Y-%m-%d",
        "%d %B %Y",
        "%d %b %Y",
        "%B %d, %Y",
        "%b %d, %Y",
        "%d %b %Y",
        "%b %Y",
        "%B %Y",
        "%Y",
    ):
        try:
            return datetime.strptime(s[:50].strip(), fmt)
        except ValueError:
            continue
    # Try to extract year
    m = re.search(r"20[2-3][0-9]", s)
    if m:
        try:
            return datetime(int(m.group(0)), 1, 1)
        except ValueError:
            pass
    return None


def scrape_conferenceindex(url):
    """Scrape conferenceindex.org-style table pages."""
    out = []
    try:
        r = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=15)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "html.parser")
        tables = soup.find_all("table")
        for table in tables:
            rows = table.find_all("tr")
            for row in rows[1:]:
                cells = row.find_all(["td", "th"])
                if len(cells) >= 2:
                    name = cells[0].get_text(strip=True) if cells[0] else ""
                    date_loc = cells[1].get_text(strip=True) if len(cells) > 1 else ""
                    link = cells[0].find("a") if cells[0] else None
                    href = (link.get("href") or "").strip() if link else ""
                    if href and not href.startswith("http"):
                        href = url.split("/")[0] + "//" + url.split("/")[2] + href
                    if name:
                        out.append({
                            "name": name[:200],
                            "date_str": date_loc[:200],
                            "url": href or url,
                            "source": url,
                        })
    except Exception as e:
        print("Error scraping %s: %s" % (url, e), file=sys.stderr)
    return out


def scrape_generic_list(url):
    """Scrape page for links that look like conference names + date-like text nearby."""
    out = []
    try:
        r = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=15)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "html.parser")
        for a in soup.find_all("a", href=True):
            name = a.get_text(strip=True)
            if len(name) < 10 or len(name) > 150:
                continue
            parent = a.parent
            date_str = ""
            if parent:
                date_str = parent.get_text(strip=True)[:150]
            href = a["href"]
            if not href.startswith("http"):
                base = "/".join(url.split("/")[:3])
                href = base + href if href.startswith("/") else base + "/" + href
            out.append({
                "name": name[:200],
                "date_str": date_str,
                "url": href,
                "source": url,
            })
    except Exception as e:
        print("Error scraping %s: %s" % (url, e), file=sys.stderr)
    return out


def get_default_sources():
    """Default list of conference listing URLs to scrape."""
    return [
        "https://www.conferenceindex.org/conferences/computer-science",
        "https://www.conferenceindex.org/conferences/information-technology",
        "https://research.com/conferences",
    ]


def _read_urls_from_file(path):
    """Read non-comment, non-empty URLs from a file. Returns list."""
    urls = []
    if not path.exists():
        return urls
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#"):
                urls.append(line)
    return urls


def load_sources():
    """Load URLs from config: conference_sources.txt + cybersecurity_conference_sources.txt."""
    config_dir = project_root / "config"
    urls = []
    for name in ("conference_sources.txt", "cybersecurity_conference_sources.txt"):
        urls.extend(_read_urls_from_file(config_dir / name))
    # Dedupe preserving order
    seen = set()
    unique = []
    for u in urls:
        if u not in seen:
            seen.add(u)
            unique.append(u)
    if unique:
        return unique
    return get_default_sources()


def main():
    today = datetime.utcnow().date()
    end_date = today + timedelta(days=NEXT_YEAR_DAYS)
    all_confs = []
    seen = set()

    sources = load_sources()
    print("Scraping %d source(s) for conferences in the next 12 months..." % len(sources))

    for url in sources:
        if "conferenceindex" in url:
            items = scrape_conferenceindex(url)
        else:
            items = scrape_generic_list(url)
        for c in items:
            key = (c["name"].lower(), c.get("url", ""))
            if key in seen:
                continue
            seen.add(key)
            dt = parse_date(c.get("date_str") or "")
            if dt:
                c["start_date"] = dt.strftime("%Y-%m-%d")
                if dt.date() > end_date:
                    continue
            else:
                c["start_date"] = None
            c["category"] = ""
            all_confs.append(c)

    # Sort by start_date
    all_confs.sort(key=lambda x: (x.get("start_date") or "9999-99-99", x["name"]))

    out_path = OUTPUT_DIR / "conferences.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(all_confs, f, indent=2, ensure_ascii=False)

    csv_path = OUTPUT_DIR / "conferences.csv"
    with open(csv_path, "w", encoding="utf-8") as f:
        f.write("name,start_date,date_str,location,url,source,category\n")
        for c in all_confs:
            name = (c.get("name") or "").replace('"', '""')
            f.write('"%s","%s","%s","%s","%s","%s","%s"\n' % (
                name,
                c.get("start_date") or "",
                (c.get("date_str") or "").replace('"', '""'),
                (c.get("location") or "").replace('"', '""'),
                c.get("url") or "",
                (c.get("source") or "").replace('"', '""'),
                (c.get("category") or "").replace('"', '""'),
            ))

    print("Saved %d conferences to %s and %s" % (len(all_confs), out_path, csv_path))
    return 0


if __name__ == "__main__":
    sys.exit(main())
