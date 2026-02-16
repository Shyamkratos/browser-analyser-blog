# Malicious Chrome Extension Identifier

System to identify, track, and remove malicious Chrome extensions by:

1. Collecting blog URLs about malicious extensions  
2. Using an AI agent to scrape extension names/IDs from blogs  
3. Matching extension names to IDs using multiple databases (CRXcavator, Algolia, Chrome Web Store, Hexacorn)  
4. Checking existence on the Chrome Web Store  
5. Checking existence in client workspaces (Chrome Management API)  
6. Removing and reporting malicious extensions  

## Project structure

- **config/** – Database config, API keys (env), blog sources, client config, AI extraction prompt  
- **data/raw/** – Blog URLs, scraped content, extension mentions  
- **data/processed/** – Extension names, matched IDs, verified malicious list  
- **data/reports/** – Scan reports, removal logs, Chrome store reports  
- **docker/** – Dockerfiles and Compose for API and scraper  
- **src/collectors/** – Blog collector, content scraper, AI agent scraper  
- **src/matchers/** – CRXcavator, Algolia, Chrome Store, Hexacorn, multi-source matcher  
- **src/verifiers/** – Chrome Store checker, workspace checker, security analyzer  
- **src/actions/** – Workspace remover, Chrome reporter, notification service  
- **src/database/** – DB manager, cache, models  
- **src/utils/** – Logger, API client, retry, validators  
- **api/** – FastAPI app, endpoints, middleware  
- **scripts/** – Setup, update blog sources, daily scan, export reports  
- **tests/** – Unit, integration, e2e  
- **docs/** – API, databases, deployment, architecture  

## Two main API endpoints

1. **POST /api/v1/check-chrome-store** – Request: `{ "extension_ids": ["id1", "id2", ...] }`.  
   Response: per-extension `exists`, `name`, `status`, plus `exists_count` and `removed_count`.

2. **POST /api/v1/check-workspace** – Request: `{ "client_id": "...", "extension_ids": ["id1", ...] }`.  
   Response: per-extension `installed`, `name`, `user_count`, `users`, plus `installed_count` and `total_affected_users`.

## Quick start

See **docs/SETUP.md** for full setup. In short:

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt   # needs internet
cp .env.example .env               # then edit .env if you add API keys
python scripts/setup_databases.py
export PYTHONPATH=.                # Windows: set PYTHONPATH=.
uvicorn api.main:app --reload --port 8000
```

Open **http://localhost:8000/docs** for interactive API docs. No API keys are required to run the API or use the Chrome Web Store check endpoints.

## AI extraction prompt

The prompt used for extracting extension names/IDs from blog HTML is in **config/ai-extraction-prompt.txt**. It expects the placeholder `{{ $json.data }}` to be replaced with the HTML content. The pipeline uses this with Claude or GPT to produce structured JSON (extensions array, metadata, enrichment tasks).

## Environment variables

See **.env.example** for:

- API keys: CRXcavator, Anthropic, OpenAI, Algolia  
- Google: GOOGLE_CREDENTIALS_PATH, GOOGLE_CLOUD_PROJECT  
- App: LOG_LEVEL, API_PORT, CHROME_STORE_DELAY_SECONDS  
- Optional: REQUIRE_API_AUTH, API_KEY, NOTIFICATION_WEBHOOK_URL  

## Documentation

- **docs/API.md** – API reference  
- **docs/DATABASES.md** – Data sources and Hexacorn setup  
- **docs/DEPLOYMENT.md** – Local, Docker, production  
- **docs/ARCHITECTURE.md** – Pipeline and components  

## License

Use according to your organization’s policy. Respect robots.txt and terms of service of third-party APIs and scraped sites.
