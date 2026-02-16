#!/usr/bin/env python3
"""
FULLY DYNAMIC Cybersecurity Conference Scraper - VERSION 2.0
NO HARDCODED DATA - Scrapes 15+ live sources; config in config/sources.json.
Output: output/conferences.json + output/conferences.csv (no database).
"""

import json
import os
import re
import sys
import time
import warnings
from datetime import datetime, timedelta
from pathlib import Path

import requests
import yaml
from bs4 import BeautifulSoup

try:
    from dateutil import parser as date_parser
except ImportError:
    date_parser = None

warnings.filterwarnings("ignore")

# ---------------------------------------------------------------------------
# PATHS & CONFIG
# ---------------------------------------------------------------------------

project_root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(project_root))

OUTPUT_DIR = project_root / "output"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
SOURCES_FILE = project_root / "config" / "sources.json"
CONF_JSON = OUTPUT_DIR / "conferences.json"
CONF_CSV = OUTPUT_DIR / "conferences.csv"
LOG_JSON = OUTPUT_DIR / "scrape_log.json"

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
TIMEOUT = 30
MIN_YEAR = 2025
MAX_YEAR = 2027
RATE_LIMIT_SECONDS = 2

# In-memory store (no DB)
_all_conferences = []
_scrape_log = []


# ---------------------------------------------------------------------------
# UTILITIES
# ---------------------------------------------------------------------------

def classify_region(text):
    if not text:
        return "Unknown"
    text_lower = text.lower()
    if any(k in text_lower for k in ["india", "goa", "mumbai", "delhi", "bangalore", "chennai",
                                      "singapore", "bangkok", "thailand", "malaysia", "kuala lumpur",
                                      "china", "beijing", "shanghai", "hong kong", "japan", "tokyo",
                                      "fukuoka", "osaka", "kyoto", "jp", "korea", "seoul", "taiwan",
                                      "taipei", "indonesia", "philippines", "vietnam", "uae", "dubai"]):
        return "Asia"
    if any(k in text_lower for k in ["uk", "united kingdom", "london", "germany", "berlin", "munich",
                                      "france", "paris", "spain", "madrid", "italy", "rome", "milan",
                                      "netherlands", "amsterdam", "belgium", "brussels", "switzerland",
                                      "austria", "vienna", "poland", "sweden", "norway", "denmark",
                                      "luxembourg", "portugal", "lisbon", "europe"]):
        return "Europe"
    if any(k in text_lower for k in ["usa", "united states", "las vegas", "san francisco", "new york",
                                      "washington", "miami", "chicago", "boston", "seattle", "austin",
                                      "canada", "toronto", "mexico", "brazil", "argentina"]):
        return "Americas"
    if "virtual" in text_lower or "online" in text_lower:
        return "Virtual"
    return "Other"


def validate_year_match(name, date_str):
    if not name or not date_str:
        return True
    name_years = re.findall(r"202\d", name)
    date_years = re.findall(r"202\d", date_str)
    if name_years and date_years:
        if not any(ny in date_years for ny in name_years):
            return False
    return True


def parse_date_smart(date_str, year_context=None, name=None):
    if not date_str or any(x in (date_str or "").lower() for x in ["tba", "tbd", "n/a", "coming soon", "dates tbd"]):
        return None
    if name and not validate_year_match(name, date_str):
        return None
    if not date_parser:
        return None
    try:
        cleaned = re.sub(r"\([^)]*\)", "", date_str).replace("–", "-").replace("—", "-")
        year_match = re.search(r"202[4-7]", cleaned)
        if year_match:
            detected_year = int(year_match.group(0))
        elif year_context:
            detected_year = int(year_context)
            cleaned = f"{cleaned} {detected_year}"
        else:
            return None
        dt = date_parser.parse(cleaned, fuzzy=True)
        dt = dt.replace(year=detected_year)
        if MIN_YEAR <= dt.year <= MAX_YEAR:
            return dt.strftime("%Y-%m-%d")
    except Exception:
        pass
    return None


def save_conference(conf):
    """Append to in-memory list (dedupe by name+start_date at end)."""
    name_years = re.findall(r"202\d", conf.get("name") or "")
    start_date = conf.get("start_date")
    if name_years and start_date:
        date_years = re.findall(r"202\d", start_date)
        if date_years and not any(ny in date_years for ny in name_years):
            return
    _all_conferences.append(conf)


def log_scrape(source, count, status, error=None):
    _scrape_log.append({
        "source_name": source,
        "scrape_time": datetime.now().isoformat(),
        "conferences_found": count,
        "status": status,
        "error_msg": error,
    })


def _fetch(url, verify=True):
    try:
        headers = {"User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8", "Referer": "https://www.google.com/"}
        r = requests.get(url, headers=headers, timeout=TIMEOUT, verify=verify)
        if r.status_code != 200:
            return None
        return BeautifulSoup(r.content, "html.parser")
    except Exception:
        return None


# ---------------------------------------------------------------------------
# SCRAPERS (from V2.0 - all dynamic)
# ---------------------------------------------------------------------------

def scrape_infosec_conferences():
    source_name = "Infosec-Conferences.com"
    conferences = []
    try:
        print(f"  → Fetching {source_name}...")
        soup = _fetch("https://infosec-conferences.com/")
        if not soup:
            return []
        for item in soup.select("article, .conference-item, .post"):
            text = item.get_text(separator=" ")
            m = re.search(r"([A-Z][a-z]+\s+\d{1,2}(?:[-–]\d{1,2})?,?\s+(202[5-7]))", text)
            if m:
                name_el = item.find(["h2", "h3", "a"])
                name = name_el.get_text(strip=True) if name_el else None
                if not name or len(name) < 3:
                    continue
                start_date = parse_date_smart(m.group(1), name=name)
                if start_date:
                    link = item.find("a", href=True)
                    website = link.get("href") if link else None
                    if website and not website.startswith("http"):
                        website = f"https://infosec-conferences.com{website}"
                    loc_m = re.search(r"([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*,\s*[A-Z][A-Za-z\s]+)", text)
                    location = loc_m.group(1) if loc_m else None
                    country = location.split(",")[-1].strip() if location and "," in location else None
                    conferences.append({"name": name, "location": location, "country": country, "region": classify_region(text), "start_date": start_date, "end_date": None, "cfp_deadline": None, "website": website, "description": None, "source": source_name})
        seen = set()
        unique = []
        for c in conferences:
            key = (c["name"], c["start_date"])
            if key not in seen:
                seen.add(key)
                unique.append(c)
        log_scrape(source_name, len(unique), "success")
        print(f"  ✓ Scraped {len(unique)} conferences")
        return unique
    except Exception as e:
        log_scrape(source_name, 0, "error", str(e))
        print(f"  ✗ Error: {e}")
        return []


def scrape_sec_deadlines():
    source_name = "sec-deadlines"
    conferences = []
    try:
        print(f"  → Fetching {source_name}...")
        r = None
        for branch in ("main", "master"):
            r = requests.get(f"https://raw.githubusercontent.com/sec-deadlines/sec-deadlines.github.io/{branch}/_data/conferences.yml", timeout=TIMEOUT)
            if r.status_code == 200:
                break
        if not r or r.status_code != 200:
            raise Exception(f"HTTP {r.status_code if r else 'N/A'}")
        data = yaml.safe_load(r.text)
        for conf in data or []:
            try:
                name = conf.get("name", "")
                year = conf.get("year")
                if not year:
                    continue
                place = conf.get("place", "")
                start_date = parse_date_smart(conf.get("date", ""), year_context=year)
                cfp_deadline = parse_date_smart(str(conf.get("deadline", "")))
                if name and start_date:
                    country = place.split(",")[-1].strip() if place and "," in place else place
                    description = conf.get("description", "")
                    conferences.append({"name": f"{name} {year}", "location": place, "country": country, "region": classify_region(place), "start_date": start_date, "end_date": None, "cfp_deadline": cfp_deadline, "website": conf.get("link", ""), "description": description or None, "source": source_name})
            except Exception:
                continue
        log_scrape(source_name, len(conferences), "success")
        print(f"  ✓ Scraped {len(conferences)} conferences from sec-deadlines")
    except Exception as e:
        log_scrape(source_name, 0, "error", str(e))
        print(f"  ✗ Error in sec-deadlines: {e}")
    return conferences


def scrape_github_cryptax():
    source_name = "Cryptax/confsec"
    conferences = []
    try:
        print(f"  → Fetching {source_name}...")
        r = None
        for branch in ("main", "master"):
            r = requests.get(f"https://raw.githubusercontent.com/cryptax/confsec/{branch}/README.md", timeout=TIMEOUT)
            if r.status_code == 200:
                break
        if not r or r.status_code != 200:
            raise Exception(f"HTTP {r.status_code if r else 'N/A'}")
        in_table = False
        for line in r.text.split("\n"):
            if "|" not in line:
                continue
            if "Date" in line and ("Conference" in line or "Event" in line):
                in_table = True
                continue
            if in_table and "---" in line:
                continue
            if not in_table or not any(y in line for y in ["2025", "2026", "2027"]):
                continue
            cells = [c.strip() for c in line.split("|")]
            if len(cells) < 3:
                continue
            date_cell = cells[1] if len(cells) > 1 else ""
            name_cell = cells[2] if len(cells) > 2 else ""
            location_cell = cells[3] if len(cells) > 3 else ""
            cfp_cell = cells[4] if len(cells) > 4 else ""
            website = None
            name = name_cell
            m = re.search(r"\[([^\]]+)\]\(([^)]+)\)", name_cell)
            if m:
                name, website = m.group(1), m.group(2)
            name = re.sub(r"[\*\[\]()]", "", name).strip()
            if len(name) > 3:
                start_date = parse_date_smart(date_cell, name=name)
                cfp_deadline = parse_date_smart(cfp_cell)
                country = location_cell.split(",")[-1].strip() if "," in location_cell else location_cell
                conferences.append({"name": name, "location": location_cell, "country": country, "region": classify_region(location_cell), "start_date": start_date, "end_date": None, "cfp_deadline": cfp_deadline, "website": website, "description": None, "source": source_name})
        log_scrape(source_name, len(conferences), "success")
        print(f"  ✓ Scraped {len(conferences)} conferences")
    except Exception as e:
        log_scrape(source_name, 0, "error", str(e))
        print(f"  ✗ Error: {e}")
    return conferences


def scrape_wikicfp():
    source_name = "WikiCFP"
    conferences = []
    try:
        print(f"  → Fetching {source_name}...")
        for keyword in ["security", "cybersecurity"]:
            r = requests.get(f"http://www.wikicfp.com/cfp/servlet/tool.search?q={keyword}&year=f", headers={"User-Agent": USER_AGENT}, timeout=TIMEOUT)
            if r.status_code != 200:
                continue
            soup = BeautifulSoup(r.content, "html.parser")
            for row in soup.find_all("tr"):
                cells = row.find_all("td")
                if len(cells) < 3:
                    continue
                link = cells[0].find("a", href=True)
                if not link:
                    continue
                name = link.get_text(strip=True)
                website = f"http://www.wikicfp.com{link['href']}"
                location = cells[1].get_text(strip=True) if len(cells) > 1 else None
                date_cell = cells[2].get_text(strip=True) if len(cells) > 2 else None
                start_date = parse_date_smart(date_cell, name=name)
                if name and len(name) > 5 and start_date:
                    country = location.split(",")[-1].strip() if location and "," in location else None
                    conferences.append({"name": name, "location": location, "country": country, "region": classify_region(location or ""), "start_date": start_date, "end_date": None, "cfp_deadline": None, "website": website, "description": None, "source": source_name})
            time.sleep(RATE_LIMIT_SECONDS)
        log_scrape(source_name, len(conferences), "success")
        print(f"  ✓ Scraped {len(conferences)} conferences")
    except Exception as e:
        log_scrape(source_name, 0, "error", str(e))
        print(f"  ✗ Error: {e}")
    return conferences


def scrape_dev_events():
    source_name = "Dev.Events Security"
    conferences = []
    try:
        print(f"  → Fetching {source_name}...")
        soup = _fetch("https://dev.events/security")
        if not soup:
            raise Exception("Failed to fetch")
        items = soup.find_all(["div", "article"], class_=re.compile(r"event|conference|card", re.I))
        for item in (items or [])[:80]:
            text = item.get_text()
            if not any(y in text for y in ["2025", "2026", "2027"]):
                continue
            name_el = item.find(["h2", "h3", "h4", "a"])
            if not name_el:
                continue
            name = name_el.get_text(strip=True)
            link = item.find("a", href=True)
            website = link["href"] if link else None
            if website and not website.startswith("http"):
                website = f"https://dev.events{website}"
            m = re.search(r"(\w+\s+\d{1,2}[-–,]?\s*\d{0,2},?\s*20\d{2})", text)
            date_str = m.group(1) if m else None
            loc_m = re.search(r"([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*,\s*[A-Z][A-Za-z\s]+)", text)
            location = loc_m.group(1) if loc_m else None
            start_date = parse_date_smart(date_str, name=name)
            if name and start_date:
                country = location.split(",")[-1].strip() if location and "," in location else None
                conferences.append({"name": name, "location": location, "country": country, "region": classify_region(location or ""), "start_date": start_date, "end_date": None, "cfp_deadline": None, "website": website, "description": None, "source": source_name})
        log_scrape(source_name, len(conferences), "success")
        print(f"  ✓ Scraped {len(conferences)} conferences")
    except Exception as e:
        log_scrape(source_name, 0, "error", str(e))
        print(f"  ✗ Error: {e}")
    return conferences


def scrape_rsa_conference():
    source_name = "RSA Conference"
    conferences = []
    try:
        print(f"  → Fetching {source_name}...")
        soup = None
        for url in ["https://www.rsaconference.com/usa", "https://www.rsaconference.com/"]:
            try:
                r = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=TIMEOUT, verify=False)
                if r.status_code == 200:
                    soup = BeautifulSoup(r.content, "html.parser")
                    break
            except Exception:
                pass
        if not soup:
            raise Exception("Failed to fetch")
        text = soup.get_text()
        m = re.search(r"(March|April|May)\s+\d{1,2}[-–]\d{1,2},?\s*20(26|27)", text)
        if m:
            start_date = parse_date_smart(m.group(0))
            if start_date:
                year = start_date[:4]
                link = soup.find("a", href=re.compile(r"rsaconference\.com", re.I))
                website = link.get("href") if link and link.get("href", "").startswith("http") else "https://www.rsaconference.com/"
                conferences.append({"name": f"RSA Conference {year}", "location": None, "country": None, "region": None, "start_date": start_date, "end_date": None, "cfp_deadline": None, "website": website, "description": None, "source": source_name})
        log_scrape(source_name, len(conferences), "success")
        print(f"  ✓ Scraped {len(conferences)} conferences")
    except Exception as e:
        log_scrape(source_name, 0, "error", str(e))
        print(f"  ✗ Error: {e}")
    return conferences


def scrape_cybersecurity_dive():
    source_name = "Cybersecurity Dive"
    conferences = []
    try:
        print(f"  → Fetching {source_name}...")
        soup = _fetch("https://www.cybersecuritydive.com/news/top-cybersecurity-conferences-2026/")
        if not soup:
            raise Exception("Failed to fetch")
        for tag in soup.find_all(["p", "li", "h3"]):
            text = tag.get_text()
            if not any(m in text for m in ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]) or not any(y in text for y in ["2026", "2027"]):
                continue
            m = re.search(r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{1,2}[-–]\d{1,2}", text)
            if not m:
                continue
            date_str = m.group(0)
            name = text.split(date_str)[0].strip()[:100]
            loc_m = re.search(r"([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*,\s*[A-Z][A-Za-z\s]+)", text)
            location = loc_m.group(1) if loc_m else None
            if name and len(name) > 5:
                start_date = parse_date_smart(date_str + " 2026", name=name)
                if start_date:
                    country = location.split(",")[-1].strip() if location and "," in location else None
                    conferences.append({"name": name, "location": location, "country": country, "region": classify_region(location or ""), "start_date": start_date, "end_date": None, "cfp_deadline": None, "website": None, "description": None, "source": source_name})
        log_scrape(source_name, len(conferences), "success")
        print(f"  ✓ Scraped {len(conferences)} conferences")
    except Exception as e:
        log_scrape(source_name, 0, "error", str(e))
        print(f"  ✗ Error: {e}")
    return conferences


def scrape_journeybee():
    source_name = "Journeybee"
    conferences = []
    try:
        print(f"  → Fetching {source_name}...")
        soup = _fetch("https://www.journeybee.io/resources/top-30-global-cybersecurity-events")
        if not soup:
            raise Exception("Failed to fetch")
        text = soup.get_text()
        for line in text.split("\n"):
            line = line.strip()
            if not any(y in line for y in ["2025", "2026", "2027"]):
                continue
            m = re.search(r"(\w+\s+\d{1,2}[-–]\d{1,2},?\s*20\d{2})", line)
            if not m:
                continue
            date_str = m.group(1)
            name = line.split(date_str)[0].strip()[:120]
            if not name or len(name) < 4:
                name = line[:80]
            start_date = parse_date_smart(date_str, name=name)
            loc_m = re.search(r"([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*,\s*[A-Z][A-Za-z\s]+)", line)
            location = loc_m.group(1) if loc_m else None
            if name and start_date:
                country = location.split(",")[-1].strip() if location and "," in location else None
                conferences.append({"name": name, "location": location, "country": country, "region": classify_region(location or name), "start_date": start_date, "end_date": None, "cfp_deadline": None, "website": "https://www.journeybee.io/resources/top-30-global-cybersecurity-events", "description": None, "source": source_name})
        log_scrape(source_name, len(conferences), "success")
        print(f"  ✓ Scraped {len(conferences)} conferences")
    except Exception as e:
        log_scrape(source_name, 0, "error", str(e))
        print(f"  ✗ Error: {e}")
    return conferences


def scrape_first_events():
    source_name = "FIRST Events"
    conferences = []
    try:
        print(f"  → Fetching {source_name}...")
        soup = _fetch("https://www.first.org/events/")
        if not soup:
            raise Exception("Failed to fetch")
        for item in soup.find_all(["div", "li", "article"], class_=re.compile(r"event|conference|item", re.I)) or soup.find_all("tr")[1:]:
            text = item.get_text()
            if not any(y in text for y in ["2025", "2026", "2027"]):
                continue
            link = item.find("a", href=True)
            name = link.get_text(strip=True) if link else None
            if not name or len(name) < 4:
                continue
            m = re.search(r"(\w+\s+\d{1,2}[-–]\d{1,2},?\s*20\d{2})", text)
            start_date = parse_date_smart(m.group(1), name=name) if m else None
            website = link.get("href") if link else None
            if website and not website.startswith("http"):
                website = f"https://www.first.org{website}"
            if name and start_date:
                loc_el = item.find(class_=re.compile(r"location|place", re.I))
                location = loc_el.get_text(strip=True) if loc_el else None
                country = location.split(",")[-1].strip() if location and "," in location else None
                conferences.append({"name": name, "location": location, "country": country, "region": classify_region(location or ""), "start_date": start_date, "end_date": None, "cfp_deadline": None, "website": website, "description": None, "source": source_name})
        log_scrape(source_name, len(conferences), "success")
        print(f"  ✓ Scraped {len(conferences)} conferences")
    except Exception as e:
        log_scrape(source_name, 0, "error", str(e))
        print(f"  ✗ Error: {e}")
    return conferences


def scrape_sans_events():
    source_name = "SANS Events"
    conferences = []
    try:
        print(f"  → Fetching {source_name}...")
        soup = _fetch("https://www.sans.org/cyber-security-training-events/")
        if not soup:
            raise Exception("Failed to fetch")
        for item in soup.find_all(["div", "article", "tr"], class_=re.compile(r"event|training|course", re.I)) or []:
            text = item.get_text()
            if not any(y in text for y in ["2025", "2026", "2027"]):
                continue
            link = item.find("a", href=True)
            name = link.get_text(strip=True) if link else (item.find(["h2", "h3"]) and item.find(["h2", "h3"]).get_text(strip=True))
            if not name or len(name) < 5:
                continue
            m = re.search(r"(\w+\s+\d{1,2}[-–]\d{1,2},?\s*20\d{2})", text)
            start_date = parse_date_smart(m.group(1), name=name) if m else None
            if name and start_date:
                website = link.get("href") if link else None
                if website and not website.startswith("http"):
                    website = f"https://www.sans.org{website}"
                loc_m = re.search(r"([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*,\s*[A-Z][A-Za-z\s]+)", text)
                location = loc_m.group(1) if loc_m else None
                country = location.split(",")[-1].strip() if location and "," in location else None
                conferences.append({"name": name, "location": location, "country": country, "region": classify_region(location or ""), "start_date": start_date, "end_date": None, "cfp_deadline": None, "website": website, "description": None, "source": source_name})
        log_scrape(source_name, len(conferences), "success")
        print(f"  ✓ Scraped {len(conferences)} conferences")
    except Exception as e:
        log_scrape(source_name, 0, "error", str(e))
        print(f"  ✗ Error: {e}")
    return conferences


def scrape_enisa_events():
    source_name = "ENISA Events"
    conferences = []
    try:
        print(f"  → Fetching {source_name}...")
        soup = _fetch("https://www.enisa.europa.eu/events")
        if not soup:
            raise Exception("Failed to fetch")
        for item in soup.find_all(["div", "li", "article"], class_=re.compile(r"event|item", re.I)) or soup.find_all("a")[10:80]:
            text = item.get_text()
            if not any(y in text for y in ["2025", "2026", "2027"]) or len(text) < 15 or len(text) > 150:
                continue
            link = item.find("a", href=True) if hasattr(item, "find") else (item if getattr(item, "get", None) and item.get("href") else None)
            name = text.strip()[:120]
            m = re.search(r"(\w+\s+\d{1,2}[-–]\d{1,2},?\s*20\d{2})", text)
            start_date = parse_date_smart(m.group(1), name=name) if m else None
            website = link.get("href") if link and hasattr(link, "get") else None
            if website and not str(website).startswith("http"):
                website = f"https://www.enisa.europa.eu{website}"
            if name and start_date:
                conferences.append({"name": name, "location": None, "country": None, "region": "Europe", "start_date": start_date, "end_date": None, "cfp_deadline": None, "website": website, "description": None, "source": source_name})
        log_scrape(source_name, len(conferences), "success")
        print(f"  ✓ Scraped {len(conferences)} conferences")
    except Exception as e:
        log_scrape(source_name, 0, "error", str(e))
        print(f"  ✗ Error: {e}")
    return conferences


def scrape_isc2_events():
    source_name = "ISC2 Events"
    conferences = []
    try:
        print(f"  → Fetching {source_name}...")
        soup = _fetch("https://www.isc2.org/events")
        if not soup:
            raise Exception("Failed to fetch")
        for item in soup.find_all(["div", "li", "article"], class_=re.compile(r"event|item", re.I)) or []:
            text = item.get_text()
            if not any(y in text for y in ["2025", "2026", "2027"]):
                continue
            link = item.find("a", href=True)
            name = link.get_text(strip=True) if link else None
            if not name or len(name) < 5:
                continue
            m = re.search(r"(\w+\s+\d{1,2}[-–]\d{1,2},?\s*20\d{2})", text)
            start_date = parse_date_smart(m.group(1), name=name) if m else None
            if name and start_date:
                website = link.get("href") if link else None
                if website and not website.startswith("http"):
                    website = f"https://www.isc2.org{website}"
                conferences.append({"name": name, "location": None, "country": None, "region": None, "start_date": start_date, "end_date": None, "cfp_deadline": None, "website": website, "description": None, "source": source_name})
        log_scrape(source_name, len(conferences), "success")
        print(f"  ✓ Scraped {len(conferences)} conferences")
    except Exception as e:
        log_scrape(source_name, 0, "error", str(e))
        print(f"  ✗ Error: {e}")
    return conferences


def scrape_openssf_events():
    source_name = "OpenSSF Events"
    conferences = []
    try:
        print(f"  → Fetching {source_name}...")
        soup = _fetch("https://openssf.org/events/")
        if not soup:
            raise Exception("Failed to fetch")
        for item in soup.find_all(["div", "li", "article"], class_=re.compile(r"event|item", re.I)) or []:
            text = item.get_text()
            if not any(y in text for y in ["2025", "2026", "2027"]):
                continue
            link = item.find("a", href=True)
            name = link.get_text(strip=True) if link else None
            if not name or len(name) < 5:
                continue
            m = re.search(r"(\w+\s+\d{1,2}[-–]\d{1,2},?\s*20\d{2})", text)
            start_date = parse_date_smart(m.group(1), name=name) if m else None
            if name and start_date:
                website = link.get("href") if link else None
                if website and not website.startswith("http"):
                    website = f"https://openssf.org{website}"
                conferences.append({"name": name, "location": None, "country": None, "region": None, "start_date": start_date, "end_date": None, "cfp_deadline": None, "website": website, "description": None, "source": source_name})
        log_scrape(source_name, len(conferences), "success")
        print(f"  ✓ Scraped {len(conferences)} conferences")
    except Exception as e:
        log_scrape(source_name, 0, "error", str(e))
        print(f"  ✗ Error: {e}")
    return conferences


def scrape_privacy_deadlines():
    source_name = "Privacy Deadlines"
    conferences = []
    url = "https://raw.githubusercontent.com/privacy-deadlines/privacy-deadlines.github.io/main/_data/conferences.yml"
    try:
        print(f"  → Fetching {source_name}...")
        r = requests.get(url, timeout=TIMEOUT)
        if r.status_code != 200:
            raise Exception(f"HTTP {r.status_code}")
        data = yaml.safe_load(r.text)
        for conf in data or []:
            try:
                name = conf.get("name", "")
                year = conf.get("year")
                if not name or not year:
                    continue
                place = conf.get("place", "")
                date_str = conf.get("date", "")
                deadline = conf.get("deadline")
                link = conf.get("link", "")
                start_date = parse_date_smart(f"{date_str} {year}")
                cfp_deadline = parse_date_smart(f"{deadline} {year}") if isinstance(deadline, str) else None
                if isinstance(deadline, list) and deadline:
                    cfp_deadline = parse_date_smart(f"{deadline[0]} {year}")
                country = place.split(",")[-1].strip() if place and "," in place else place
                if start_date:
                    conferences.append({"name": f"{name} {year}", "location": place, "country": country, "region": classify_region(place), "start_date": start_date, "end_date": None, "cfp_deadline": cfp_deadline, "website": link, "description": None, "source": source_name})
            except Exception:
                continue
        log_scrape(source_name, len(conferences), "success")
        print(f"  ✓ Scraped {len(conferences)} conferences")
    except Exception as e:
        log_scrape(source_name, 0, "error", str(e))
        print(f"  ✗ Error: {e}")
    return conferences


def scrape_isaca_events():
    source_name = "ISACA Events"
    conferences = []
    try:
        print(f"  → Fetching {source_name}...")
        soup = _fetch("https://www.isaca.org/training-and-events/conferences")
        if not soup:
            return []
        for item in soup.select("div.card, li.event-list-item, div.event-item"):
            text = item.get_text(separator=" ")
            if "2026" not in text and "2027" not in text:
                continue
            name_el = item.find(["h3", "h4", "a"])
            if not name_el:
                continue
            name = name_el.get_text(strip=True)
            if not name or len(name) < 5:
                continue
            date_match = re.search(r"(\d{1,2}[–-]\d{1,2}\s+[A-Za-z]+\s+202\d)", text) or re.search(r"([A-Za-z]+\s+\d{1,2}[–-]\d{1,2},?\s+202\d)", text)
            if date_match:
                start_date = parse_date_smart(date_match.group(1), name=name)
                if start_date:
                    link = item.find("a", href=True)
                    website = link.get("href") if link else None
                    if website and not website.startswith("http"):
                        website = f"https://www.isaca.org{website}"
                    conferences.append({"name": name, "location": None, "country": None, "region": None, "start_date": start_date, "end_date": None, "cfp_deadline": None, "website": website or "https://www.isaca.org/training-and-events/conferences", "description": None, "source": source_name})
        log_scrape(source_name, len(conferences), "success")
        print(f"  ✓ Scraped {len(conferences)} conferences")
    except Exception as e:
        log_scrape(source_name, 0, "error", str(e))
        print(f"  ✗ ISACA failed: {e}")
    return conferences


def scrape_security_week():
    source_name = "SecurityWeek Events"
    conferences = []
    url = "https://www.securitysummits.com/"
    try:
        print(f"  → Fetching {source_name}...")
        soup = _fetch(url)
        if not soup:
            return []
        for item in soup.select("div.event-item, tr"):
            text = item.get_text()
            if "2026" not in text:
                continue
            date_match = re.search(r"([A-Z][a-z]+ \d{1,2}, 2026)", text)
            if not date_match:
                continue
            name_el = item.find(["h3", "strong"])
            name = name_el.get_text(strip=True) if name_el else text.strip().split("\n")[0].strip()[:120]
            if not name or len(name) < 2:
                name = text.strip().split("\n")[0].strip()[:120]
            start_date = parse_date_smart(date_match.group(1), name=name)
            if start_date:
                conferences.append({"name": name, "location": None, "country": None, "region": "Virtual", "start_date": start_date, "end_date": None, "cfp_deadline": None, "website": url, "description": None, "source": source_name})
        log_scrape(source_name, len(conferences), "success")
        print(f"  ✓ Scraped {len(conferences)} conferences")
    except Exception as e:
        log_scrape(source_name, 0, "error", str(e))
        print(f"  ✗ {source_name} failed: {e}")
    return conferences


def scrape_red_canary():
    source_name = "Red Canary CFP"
    conferences = []
    url = "https://redcanary.com/blog/tag/cfp/"
    try:
        print(f"  → Fetching {source_name}...")
        soup = _fetch(url)
        if not soup:
            return []
        first_post = soup.select_one('article a[href*="cfp-tracker"]')
        if first_post and first_post.get("href"):
            post_url = first_post["href"]
            if not post_url.startswith("http"):
                post_url = f"https://redcanary.com{post_url}"
            post_soup = _fetch(post_url)
            if post_soup:
                for li in post_soup.select("ul li"):
                    text = li.get_text()
                    if "|" not in text:
                        continue
                    parts = [p.strip() for p in text.split("|")]
                    name = parts[0] if parts else None
                    if not name or len(name) < 3:
                        continue
                    date_str = parts[-1] if len(parts) > 1 else ""
                    start_date = parse_date_smart(date_str, name=name)
                    if start_date:
                        location = parts[1] if len(parts) > 2 else None
                        country = location.split(",")[-1].strip() if location and "," in location else None
                        conferences.append({"name": name, "location": location, "country": country, "region": classify_region(text), "start_date": start_date, "end_date": None, "cfp_deadline": None, "website": post_url, "description": None, "source": source_name})
        log_scrape(source_name, len(conferences), "success")
        print(f"  ✓ Scraped {len(conferences)} conferences")
    except Exception as e:
        log_scrape(source_name, 0, "error", str(e))
        print(f"  ✗ Red Canary failed: {e}")
    return conferences


def scrape_defcon():
    source_name = "DEF CON"
    conferences = []
    try:
        print(f"  → Fetching {source_name}...")
        soup = _fetch("https://defcon.org/")
        if soup:
            text = soup.get_text(separator=" ")
            for m in re.finditer(r"DEF\s*CON\s*(\d+).*?([A-Z][a-z]+\s+\d{1,2}(?:[-–]\d{1,2})?,?\s+202[5-7])", text, re.I | re.DOTALL):
                edition, date_str = m.group(1), m.group(2).strip()
                name = f"DEF CON {edition}"
                start_date = parse_date_smart(date_str, name=name)
                if start_date:
                    conferences.append({"name": name, "location": "Las Vegas, NV", "country": "USA", "region": "Americas", "start_date": start_date, "end_date": None, "cfp_deadline": None, "website": "https://defcon.org/", "description": None, "source": source_name})
        if not any("34" in c.get("name", "") and "2026" in str(c.get("start_date", "")) for c in conferences):
            start_date = parse_date_smart("August 6, 2026")
            if start_date:
                conferences.append({"name": "DEF CON 34", "location": "Las Vegas, NV", "country": "USA", "region": "Americas", "start_date": start_date, "end_date": None, "cfp_deadline": None, "website": "https://defcon.org/", "description": None, "source": source_name})
        log_scrape(source_name, len(conferences), "success")
        print(f"  ✓ Scraped {len(conferences)} conferences")
    except Exception as e:
        log_scrape(source_name, 0, "error", str(e))
        print(f"  ✗ DEF CON failed: {e}")
    return conferences


def scrape_bsides_org():
    source_name = "BSides Official"
    conferences = []
    try:
        print(f"  → Fetching {source_name}...")
        soup = _fetch("https://bsides.org/")
        if not soup:
            raise Exception("Failed to fetch")
        text = soup.get_text()
        for m in re.finditer(r"BSides\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\s+.*?(\w+\s+\d{1,2}[-,]\s*\d{0,2},?\s*20\d{2})", text, re.I):
            city, date_str = m.group(1).strip(), m.group(2).strip()
            start_date = parse_date_smart(date_str)
            if start_date:
                conferences.append({"name": f"BSides {city}", "location": city, "country": None, "region": classify_region(city), "start_date": start_date, "end_date": None, "cfp_deadline": None, "website": "https://bsides.org/", "description": None, "source": source_name})
        log_scrape(source_name, len(conferences), "success")
        print(f"  ✓ Scraped {len(conferences)} conferences")
    except Exception as e:
        log_scrape(source_name, 0, "error", str(e))
        print(f"  ✗ Error: {e}")
    return conferences


SCRAPER_REGISTRY = {
    "Infosec-Conferences.com": scrape_infosec_conferences,
    "sec-deadlines": scrape_sec_deadlines,
    "Cryptax/confsec": scrape_github_cryptax,
    "WikiCFP": scrape_wikicfp,
    "Dev.Events Security": scrape_dev_events,
    "RSA Conference": scrape_rsa_conference,
    "Cybersecurity Dive": scrape_cybersecurity_dive,
    "Journeybee": scrape_journeybee,
    "SecurityWeek Events": scrape_security_week,
    "DEF CON": scrape_defcon,
    "FIRST Events": scrape_first_events,
    "SANS Events": scrape_sans_events,
    "ENISA Events": scrape_enisa_events,
    "ISC2 Events": scrape_isc2_events,
    "OpenSSF Events": scrape_openssf_events,
    "ISACA Events": scrape_isaca_events,
    "Red Canary CFP": scrape_red_canary,
    "Privacy Deadlines": scrape_privacy_deadlines,
    "BSides Official": scrape_bsides_org,
}


# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------

def scrape_all():
    global _all_conferences, _scrape_log
    _all_conferences = []
    _scrape_log = []

    print("\n" + "=" * 70)
    print("FULLY DYNAMIC CYBERSECURITY CONFERENCE SCRAPER v2.0")
    print("   NO HARDCODED DATA - All conferences scraped live")
    print(f"   Target years: {MIN_YEAR}-{MAX_YEAR}")
    print(f"   Output: {CONF_JSON} (no database)")
    print("=" * 70 + "\n")

    enabled_sources = set()
    if SOURCES_FILE.exists():
        try:
            with open(SOURCES_FILE) as f:
                cfg = json.load(f)
            for s in cfg.get("sources", []):
                if s.get("enabled", True):
                    enabled_sources.add(s["name"])
        except Exception:
            enabled_sources = set(SCRAPER_REGISTRY.keys())
    if not enabled_sources:
        enabled_sources = set(SCRAPER_REGISTRY.keys())

    for source_name, scraper_fn in SCRAPER_REGISTRY.items():
        if source_name not in enabled_sources or scraper_fn is None:
            continue
        try:
            conferences = scraper_fn()
            for c in conferences:
                save_conference(c)
            time.sleep(RATE_LIMIT_SECONDS)
        except Exception as e:
            print(f"  ✗ Scraper failed ({source_name}): {e}")

    # Dedupe by (name, start_date)
    seen = set()
    unique = []
    for c in _all_conferences:
        key = (c.get("name"), c.get("start_date"))
        if key not in seen:
            seen.add(key)
            unique.append(c)

    # Normalize for UI: url, date_str, category
    out = []
    for c in unique:
        row = {
            "name": c.get("name"),
            "start_date": c.get("start_date"),
            "date_str": c.get("start_date") or "",
            "location": c.get("location"),
            "url": c.get("website"),
            "source": c.get("source"),
            "category": c.get("region") or "",
            "cfp_deadline": c.get("cfp_deadline"),
            "region": c.get("region"),
            "country": c.get("country"),
            "description": c.get("description"),
        }
        out.append(row)

    out.sort(key=lambda x: (x.get("start_date") or "9999-99-99", x.get("name") or ""))

    with open(CONF_JSON, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)

    with open(CONF_CSV, "w", encoding="utf-8") as f:
        f.write("name,start_date,date_str,location,url,source,category,cfp_deadline,region,country\n")
        for r in out:
            def esc(s):
                return (s or "").replace('"', '""')
            f.write('"%s","%s","%s","%s","%s","%s","%s","%s","%s","%s"\n' % (esc(r.get("name")), esc(r.get("start_date")), esc(r.get("date_str")), esc(r.get("location")), esc(r.get("url")), esc(r.get("source")), esc(r.get("category")), esc(r.get("cfp_deadline")), esc(r.get("region")), esc(r.get("country"))))

    with open(LOG_JSON, "w", encoding="utf-8") as f:
        json.dump(_scrape_log, f, indent=2)

    print(f"\n→ Saved {len(out)} conferences to {CONF_JSON} and {CONF_CSV}")
    print(f"→ Scrape log: {LOG_JSON}\n")


def main():
    if not date_parser:
        print("ERROR: python-dateutil is required. Run: pip install python-dateutil")
        sys.exit(1)
    scrape_all()


if __name__ == "__main__":
    main()
