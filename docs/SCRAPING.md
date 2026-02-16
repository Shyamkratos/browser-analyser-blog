# How to run scraping

Scraping: fetch blog pages → extract extension names/IDs with the AI agent → save to `data/`.

## 1. Add blog URLs

Put at least one URL in **config/blog-sources.txt** or **data/raw/blog-urls.txt** (one URL per line; lines starting with `#` are ignored).

Example – edit **config/blog-sources.txt** and add a real article URL, e.g.:

```
https://thehackernews.com/2024/01/malicious-chrome-extensions.html
```

Or uncomment one of the existing lines (remove the `#`).

## 2. Set an LLM API key (for extraction)

In **.env**, set **one** of:

- `ANTHROPIC_API_KEY=sk-ant-...` (Claude), or  
- `OPENAI_API_KEY=sk-...` (OpenAI)

The scraper uses this to extract extension names/IDs from the scraped HTML.

## 3. Run the scraper

From the project root, with your venv activated:

```bash
cd "/Users/shyamalavannan/Documents/browser analyser blog"
source .venv/bin/activate
export PYTHONPATH=.
python scripts/run_daily_scan.py
```

**What it does:**

- Reads URLs from `config/blog-sources.txt` and `data/raw/blog-urls.txt`
- Fetches each URL (up to 10 per run) and saves HTML under **data/raw/scraped-content/**
- Sends the HTML to the LLM to extract extension mentions
- Saves results to **data/processed/** and a scan report under **data/reports/scan-reports/**

**Output locations:**

- Raw HTML: `data/raw/scraped-content/`
- Extension mentions (from AI): `data/processed/extension-mentions.json` (and related)
- Scan report: `data/reports/scan-reports/<scan_id>.json`

## Optional: sync blog URLs into the raw list

To copy URLs from **config/blog-sources.txt** into **data/raw/blog-urls.txt**:

```bash
python scripts/update_blog_sources.py
```

Then run **run_daily_scan.py** as above.
