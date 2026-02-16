# One script to run everything (no database)

Use **run.sh** to install deps, create dirs, scrape conferences, and run the UI. No database or SQL.

## Commands

From the project root (Mac/Linux):

```bash
./run.sh setup   # create venv, pip install, create output/ and data dirs
./run.sh scrape  # scrape upcoming conferences (next 12 months) → output/conferences.json
./run.sh ui      # start Streamlit UI on http://localhost:8501
./run.sh api     # start FastAPI on http://localhost:8000 (optional)
```

After any code or dependency change, run `./run.sh setup` again (or just `./run.sh scrape` / `./run.sh ui`, which run setup first).

## Flow

1. **Scrape (CLI):** `./run.sh scrape`  
   - Reads URLs from **config/conference_sources.txt** and **config/cybersecurity_conference_sources.txt** (combined; deduped). If both are empty/commented, uses built-in defaults.  
   - Saves **output/conferences.json** and **output/conferences.csv**.

2. **UI:** `./run.sh ui`  
   - Opens Streamlit at http://localhost:8501.  
   - Loads **output/conferences.json**.  
   - Filter by date, search, category.  
   - Assign a category to filtered rows, then **Save segregated files** → **output/segregated/<Category>.json**.

No database: everything is files under **output/**.
