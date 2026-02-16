"""Optional API key / JWT authentication."""

import os
from fastapi import Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware

from src.utils.logger import get_logger

logger = get_logger(__name__)

API_KEY_HEADER = "X-API-Key"
REQUIRE_AUTH = os.getenv("REQUIRE_API_AUTH", "false").lower() == "true"
API_KEY = os.getenv("API_KEY", "")


async def optional_auth_middleware(request: Request, call_next):
    """If REQUIRE_API_AUTH is true, require X-API-Key to match API_KEY."""
    if not REQUIRE_AUTH or not API_KEY:
        return await call_next(request)
    key = request.headers.get(API_KEY_HEADER)
    if key != API_KEY:
        raise HTTPException(status_code=401, detail="Invalid or missing API key")
    return await call_next(request)
