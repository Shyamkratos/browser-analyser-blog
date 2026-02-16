"""Generic async HTTP API client with rate limiting support."""

import asyncio
import os
from typing import Any, Optional

import httpx
from src.utils.logger import get_logger

logger = get_logger(__name__)

CHROME_STORE_DELAY = float(os.getenv("CHROME_STORE_DELAY_SECONDS", "0.5"))


class APIClient:
    """Async HTTP client with retries and optional rate limiting."""

    def __init__(
        self,
        base_url: str = "",
        headers: Optional[dict[str, str]] = None,
        timeout: float = 30.0,
        rate_limit_delay: Optional[float] = None,
    ):
        self.base_url = base_url.rstrip("/")
        self.headers = headers or {}
        self.timeout = timeout
        self._rate_limit_delay = rate_limit_delay
        self._last_request_time: float = 0

    async def _throttle(self) -> None:
        """Apply rate limit delay if configured."""
        if self._rate_limit_delay is None:
            return
        import time
        elapsed = time.monotonic() - self._last_request_time
        if elapsed < self._rate_limit_delay:
            await asyncio.sleep(self._rate_limit_delay - elapsed)
        self._last_request_time = time.monotonic()

    async def get(
        self,
        path: str,
        params: Optional[dict[str, Any]] = None,
        **kwargs: Any,
    ) -> httpx.Response:
        """GET request with optional rate limiting."""
        await self._throttle()
        url = f"{self.base_url}{path}" if path.startswith("/") else f"{self.base_url}/{path}"
        async with httpx.AsyncClient(
            timeout=self.timeout,
            headers={**self.headers, **kwargs.pop("headers", {})},
        ) as client:
            return await client.get(url, params=params, **kwargs)

    async def post(
        self,
        path: str,
        json: Optional[dict[str, Any]] = None,
        **kwargs: Any,
    ) -> httpx.Response:
        """POST request with optional rate limiting."""
        await self._throttle()
        url = f"{self.base_url}{path}" if path.startswith("/") else f"{self.base_url}/{path}"
        async with httpx.AsyncClient(
            timeout=self.timeout,
            headers={**self.headers, **kwargs.pop("headers", {})},
        ) as client:
            return await client.post(url, json=json, **kwargs)
