"""Simple in-memory rate limiting."""

import time
from collections import defaultdict
from fastapi import Request, HTTPException

from src.utils.logger import get_logger

logger = get_logger(__name__)

# Per-IP request counts: {ip: [(timestamp, count), ...]}
_request_counts: dict[str, list[tuple[float, int]]] = defaultdict(list)
MAX_REQUESTS_PER_MINUTE = int(__import__("os").getenv("MAX_REQUESTS_PER_MINUTE", "60"))
WINDOW_SECONDS = 60.0


def rate_limit_middleware(request: Request):
    """Dependency that raises 429 if client exceeds rate limit."""
    ip = request.client.host if request.client else "unknown"
    now = time.monotonic()
    # Prune old entries
    _request_counts[ip] = [(t, c) for t, c in _request_counts[ip] if now - t < WINDOW_SECONDS]
    total = sum(c for _, c in _request_counts[ip])
    if total >= MAX_REQUESTS_PER_MINUTE:
        raise HTTPException(status_code=429, detail="Rate limit exceeded")
    _request_counts[ip].append((now, 1))
    return None
