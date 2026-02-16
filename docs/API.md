# Malicious Chrome Extension Identifier – API

## Base URL

- Local: `http://localhost:8000`
- Docs: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Endpoints

### 1. Check Chrome Web Store existence

**POST** `/api/v1/check-chrome-store`

Check whether given extension IDs still exist on the Chrome Web Store.

**Request body:**

```json
{
  "extension_ids": [
    "fcoongackakfdmiincikmjgkedcgjkdp",
    "another32charextensionidhere..."
  ]
}
```

**Response:**

```json
{
  "results": [
    {
      "extension_id": "fcoongackakfdmiincikmjgkedcgjkdp",
      "exists": true,
      "name": "Extension Name",
      "status": "active",
      "last_checked": "2026-01-29T12:00:00Z"
    }
  ],
  "total": 1,
  "checked": 1,
  "exists_count": 1,
  "removed_count": 0
}
```

### 2. Check client workspace

**POST** `/api/v1/check-workspace`

Check which of the given extension IDs are installed in a Google Workspace (Chrome Management API).

**Request body:**

```json
{
  "client_id": "customer_id_123",
  "extension_ids": [
    "fcoongackakfdmiincikmjgkedcgjkdp"
  ]
}
```

**Response:**

```json
{
  "client_id": "customer_id_123",
  "results": [
    {
      "extension_id": "fcoongackakfdmiincikmjgkedcgjkdp",
      "installed": true,
      "name": "Extension Name",
      "user_count": 25,
      "users": ["user1@company.com", "..."],
      "version": "1.0.0"
    }
  ],
  "total_checked": 1,
  "installed_count": 1,
  "total_affected_users": 25
}
```

### 3. Check single extension

**POST** `/api/v1/check-extension`

**Request body:** `{ "extension_id": "..." }`

**Response:** Single `ChromeStoreCheckResult` (exists, name, status, last_checked).

### 4. List scan reports

**GET** `/api/v1/reports/scans`

Returns a list of scan report summaries (scan_id, started_at, counts).

## Health

**GET** `/health` – Returns `{ "status": "ok", "service": "malicious-extension-identifier" }`.

## Authentication

Optional: set `REQUIRE_API_AUTH=true` and `API_KEY`; then send `X-API-Key: <API_KEY>` on requests.
