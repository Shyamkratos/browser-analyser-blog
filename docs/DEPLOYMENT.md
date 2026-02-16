# Deployment

## Mac M1 (Apple Silicon)

Same steps as below. Use `python3` and `source .venv/bin/activate`. Docker builds use arm64 by default on M1.

## Database and SQL

**You do not need any database or SQL to run this project.** The app stores everything in JSON files under `data/` (see **docs/DATABASES.md**). PostgreSQL and Redis are optional for future use; the current code does not connect to them.

## Local development (no Docker, no database)

1. Clone and create venv:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate  # or .venv\Scripts\activate on Windows
   ```
2. Install: `pip install -r requirements.txt`
3. Copy `.env.example` to `.env` and set API keys if needed.
4. Create data dirs: `python scripts/setup_databases.py`
5. Run API: `export PYTHONPATH=.` then `uvicorn api.main:app --reload --host 0.0.0.0 --port 8000`
6. Open http://localhost:8000/docs

## Docker (API only – no database)

From project root:

```bash
docker-compose up --build
```

Or with the compose file in `docker/`:

```bash
docker-compose -f docker/docker-compose.yml up --build
```

- API will be at http://localhost:8000.
- `config/` and `data/` are mounted so config and JSON data persist. No PostgreSQL or Redis runs unless you enable them (see below).

## Docker with PostgreSQL and Redis (optional)

If you want to run Postgres and Redis in Docker (e.g. for future use or another app), use the compose file that includes them. From project root:

```bash
# Use the compose file that has Postgres and Redis uncommented
docker-compose -f docker/docker-compose.yml up --build
```

Then uncomment the `redis` and `postgres` services in **docker/docker-compose.yml** (remove the `#` in front of those blocks). Example:

```yaml
services:
  api:
    # ... as before ...
  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
  postgres:
    image: postgres:15-alpine
    environment:
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres
      POSTGRES_DB: malicious_ext
    ports:
      - "5432:5432"
```

- **Note:** The current application code does not connect to PostgreSQL or Redis; it uses file-based storage. Adding these containers only gives you running services. To use them you’d set `DATABASE_URL` and `REDIS_URL` in `.env` and add the corresponding code (e.g. SQLAlchemy, Redis client) in the app later.

## Production

- Use a process manager (e.g. Gunicorn with Uvicorn workers).
- Set `ENVIRONMENT=production`, `LOG_LEVEL=INFO`.
- Use PostgreSQL/Redis if you add persistence beyond file storage.
- Restrict CORS via `CORS_ORIGINS`.
- Enable `REQUIRE_API_AUTH` and set `API_KEY` if exposing publicly.
