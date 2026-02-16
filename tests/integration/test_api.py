"""Integration tests for API endpoints."""

import pytest
from fastapi.testclient import TestClient

# Import app from api.main - ensure PYTHONPATH includes project root
import sys
from pathlib import Path
project_root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(project_root))

from api.main import app

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    data = r.json()
    assert data.get("status") == "ok"


def test_root():
    r = client.get("/")
    assert r.status_code == 200
    data = r.json()
    assert "endpoints" in data
    assert "check_chrome_store" in data["endpoints"]


def test_check_chrome_store_empty_body():
    r = client.post("/api/v1/check-chrome-store", json={})
    assert r.status_code == 422  # validation error


def test_check_chrome_store_bulk():
    # Use a valid 32-char ID format (may or may not exist on store)
    r = client.post(
        "/api/v1/check-chrome-store",
        json={"extension_ids": ["fcoongackakfdmiincikmjgkedcgjkdp"]},
    )
    assert r.status_code == 200
    data = r.json()
    assert data["total"] == 1
    assert data["checked"] == 1
    assert len(data["results"]) == 1
    assert data["results"][0]["extension_id"] == "fcoongackakfdmiincikmjgkedcgjkdp"
