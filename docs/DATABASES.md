# Database and data sources

## Do you need a database or SQL?

**Right now: no.** The app uses **file-based JSON storage** only. No PostgreSQL, Redis, or SQL is required to run the API or scraping.

- Extension mentions, matched extensions, and scan reports are stored as JSON files under `data/processed/` and `data/reports/`.
- Caching is in-memory or file-based under `data/cache/`.
- You can run everything (API, scraping, checks) without installing or configuring any database.

**Optional later:** For production at scale you can add PostgreSQL (main store) and Redis (cache/rate limiting). The codebase is prepared for that via `config/database-config.json` and `.env` placeholders (`DATABASE_URL`, `REDIS_URL`); the actual DB/Redis integration would be added when you need it.

---

## Primary sources (external APIs)

- **CRXcavator API** – Primary for name/ID lookup and risk scores. Set `CRXCAVATOR_API_KEY`.
- **Chrome Web Store** – Direct URL check for existence (no key).
- **Chrome Management API** – Workspace presence. Set `GOOGLE_CREDENTIALS_PATH` and customer ID.
- **Algolia** – Optional name search. Set `ALGOLIA_APP_ID` and `ALGOLIA_API_KEY`.

## Historical

- **Hexacorn** – Download mapping from [Hexacorn](https://www.hexacorn.com/blog/2021/12/24/mapping-chrome-extension-ids-to-their-names/) and place at `data/hexacorn/extension_mapping.csv` (CSV with id/name columns) or equivalent JSON.

## Local storage (current – no SQL)

- **Processed data:** `data/processed/*.json` (extension mentions, matched extensions, verified malicious list)
- **Reports:** `data/reports/scan-reports/`, `removal-logs/`, `chrome-store-reports/`
- **Cache:** `data/cache/` (or in-memory)

No SQL or database server is used for this; `DBManager` in `src/database/db_manager.py` reads/writes JSON files only.
