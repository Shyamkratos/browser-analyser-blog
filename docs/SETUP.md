# Setup: What You Need to Do to Run This Project

## Mac M1 (Apple Silicon)

Use the same commands below. Python, pip, and the project dependencies work natively on M1. Use `python3` and `source .venv/bin/activate` as shown.

---

## Run these commands (in order)

Open a terminal in the project root and run:

```bash
# 1. Create virtual environment (already done if .venv exists)
python3 -m venv .venv

# 2. Activate it
source .venv/bin/activate   # macOS/Linux
# Windows:  .venv\Scripts\activate

# 3. Install dependencies (requires internet)
pip install -r requirements.txt

# 4. Create .env from example (already done if .env exists)
cp .env.example .env
# Then edit .env and add any API keys you need (see below).

# 5. Create data directories and placeholder files
python scripts/setup_databases.py

# 6. Start the API
export PYTHONPATH=.   # Windows: set PYTHONPATH=.
uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
```

Then open **http://localhost:8000/docs** in your browser.

---

## 1. Install Python dependencies (required)

From the project root (with venv activated):

```bash
pip install -r requirements.txt
```

This installs: FastAPI, Uvicorn, Pydantic, httpx (and optional: anthropic, openai, algoliasearch, google-auth).

---

## 2. Create and edit `.env` (required for API to load config)

Copy the example and edit with your values:

```bash
cp .env.example .env
```

Then open `.env` and set only what you need:

| What you want to do | What to set in `.env` | Required? |
|---------------------|----------------------|------------|
| **Run the API** (check Chrome Store / workspace) | Nothing. Leave keys empty. | No keys needed for basic API. |
| **Check Chrome Web Store** (extension exists?) | Nothing | Works without any key. |
| **Check workspace** (extensions in Google Workspace) | `GOOGLE_CREDENTIALS_PATH=/path/to/your/credentials.json` | Yes, if you use this feature. |
| **AI extraction** (scrape blogs → extract extension names/IDs) | `ANTHROPIC_API_KEY=...` **or** `OPENAI_API_KEY=...` | Yes, for daily scan / AI scraper. |
| **Name→ID matching** (CRXcavator, risk scores) | `CRXCAVATOR_API_KEY=...` | Optional; improves matching. |
| **Algolia name search** | `ALGOLIA_APP_ID=...`, `ALGOLIA_API_KEY=...` | Optional. |

So:

- **Minimum to run the API:** create `.env` (can be empty or defaults). No API keys required.
- **To use AI extraction (blog → extensions):** set either `ANTHROPIC_API_KEY` or `OPENAI_API_KEY` in `.env`.
- **To use workspace check:** set `GOOGLE_CREDENTIALS_PATH` to your Google service account JSON path.

---

## 3. Initialize data directories (recommended)

```bash
python scripts/setup_databases.py
```

This creates `data/raw/`, `data/processed/`, `data/reports/`, etc., and placeholder JSON files.

---

## 4. Run the API

```bash
# From project root, with venv activated
export PYTHONPATH=.   # or: set PYTHONPATH=. on Windows
uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
```

Then open:

- **API docs:** http://localhost:8000/docs  
- **Health:** http://localhost:8000/health  

---

## 5. Optional: API keys and LLM in detail

### Chrome Web Store checks (no key)

- **POST /api/v1/check-chrome-store** and **POST /api/v1/check-extension** work with no keys. They hit the public Chrome Web Store URLs.

### LLM for AI extraction (blog → extension list)

- Used by: `AIAgentScraper` (e.g. in `scripts/run_daily_scan.py`).
- Set **one** of:
  - `ANTHROPIC_API_KEY=sk-ant-...` (Claude) → uses `ANTHROPIC_MODEL` (default: claude-sonnet-4-20250514).
  - `OPENAI_API_KEY=sk-...` (OpenAI) → uses `OPENAI_MODEL` (default: gpt-4o).
- Get keys: [Anthropic](https://console.anthropic.com/), [OpenAI](https://platform.openai.com/api-keys).

### CRXcavator (name→ID + risk scores)

- Used by: matchers and security analyzer.
- Set: `CRXCAVATOR_API_KEY=...` (get from [CRXcavator](https://crxcavator.io/)).

### Google Workspace (workspace check/removal)

- Used by: **POST /api/v1/check-workspace** and workspace remover.
- Set: `GOOGLE_CREDENTIALS_PATH=/absolute/path/to/service-account.json`.
- You need a Google Cloud project with Chrome Management API enabled and a service account with the right scopes.

### Algolia (optional extra matcher)

- Set: `ALGOLIA_APP_ID=...`, `ALGOLIA_API_KEY=...` (only if you use Algolia for extension search).

---

## 6. What to change in config (optional)

- **config/blog-sources.txt** – Add one blog URL per line (no `#` comment) to scrape for malicious extension posts.
- **config/client-config.json** – Add your workspace/client IDs and notification emails if you use workspace features.
- **config/ai-extraction-prompt.txt** – Change only if you want to tweak the LLM prompt for extraction (placeholder `{{ $json.data }}` is replaced with HTML).

---

## 7. Quick test (no keys)

```bash
# Health
curl http://localhost:8000/health

# Check one extension on Chrome Web Store (no key needed)
curl -X POST http://localhost:8000/api/v1/check-chrome-store \
  -H "Content-Type: application/json" \
  -d '{"extension_ids":["fcoongackakfdmiincikmjgkedcgjkdp"]}'
```

---

## Summary

| Step | Command / action |
|------|-------------------|
| 1. Venv | `python3 -m venv .venv` then `source .venv/bin/activate` |
| 2. Install | `pip install -r requirements.txt` (needs internet) |
| 3. Config | `cp .env.example .env` and edit `.env` (at least leave it in place) |
| 4. Data dirs | `python scripts/setup_databases.py` |
| 5. Run API | `export PYTHONPATH=.` then `uvicorn api.main:app --reload --port 8000` |
| 6. Open | http://localhost:8000/docs |

No API keys are required to start the API and use the Chrome Store check endpoints. Add keys in `.env` when you need AI extraction, workspace checks, or CRXcavator.
