# Architecture

## Stages

1. **Data collection** – `BlogCollector` → `ContentScraper` → `AIAgentScraper`  
   - Input: blog URLs from config and `data/raw/blog-urls.txt`  
   - Output: raw HTML in `data/raw/scraped-content/`, extracted mentions (and AI output) in `data/raw/extension-mentions/`.

2. **ID resolution** – `MultiSourceMatcher`  
   - Uses CRXcavator, Algolia, Chrome Web Store search, Hexacorn.  
   - Output: `data/processed/matched-extensions.json` (name → ID with confidence).

3. **Verification** – `ChromeStoreChecker`, `WorkspaceChecker`, `SecurityAnalyzer`  
   - Check store existence, workspace presence, risk scores.  
   - Output: `data/processed/verified-malicious.json`.

4. **Actions** – `WorkspaceRemover`, `ChromeReporter`, `NotificationService`  
   - Removal logs in `data/reports/removal-logs/`, report logs in `data/reports/chrome-store-reports/`, optional webhook/email alerts.

## API

- FastAPI app in `api/main.py`.
- Two main endpoints: `POST /api/v1/check-chrome-store`, `POST /api/v1/check-workspace`.
- Optional auth and rate limiting via middleware.

## Config

- `config/database-config.json` – DB/cache settings.
- `config/api-keys.json` – Documents which env vars hold keys.
- `config/blog-sources.txt` – Initial blog URLs.
- `config/client-config.json` – Workspace/client list.
- `config/ai-extraction-prompt.txt` – LLM prompt for extraction (placeholder `{{ $json.data }}`).
