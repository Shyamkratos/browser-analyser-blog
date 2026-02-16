"""Cache for extension lookups to reduce API calls."""

import json
import os
import time
from pathlib import Path
from typing import Any, Optional

from src.utils.logger import get_logger

logger = get_logger(__name__)


class CacheManager:
    """
    In-memory + optional file cache for extension lookups.
    Production can use Redis via same interface.
    """

    def __init__(
        self,
        ttl_seconds: int = 3600,
        cache_dir: Optional[Path] = None,
    ):
        self.ttl = ttl_seconds
        self._memory: dict[str, tuple[Any, float]] = {}
        self.cache_dir = cache_dir or Path(__file__).resolve().parents[2] / "data" / "cache"
        if self.cache_dir:
            self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _key_path(self, key: str) -> Path:
        safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in key)
        return self.cache_dir / f"{safe[:64]}.json"

    def get(self, key: str) -> Optional[Any]:
        """Return cached value if present and not expired."""
        # Memory first
        if key in self._memory:
            val, expires = self._memory[key]
            if time.monotonic() < expires:
                return val
            del self._memory[key]
        # File fallback
        if self.cache_dir:
            p = self._key_path(key)
            if p.exists():
                try:
                    with open(p, encoding="utf-8") as f:
                        data = json.load(f)
                    if data.get("expires", 0) > time.time():
                        return data.get("value")
                    p.unlink(missing_ok=True)
                except (json.JSONDecodeError, OSError):
                    pass
        return None

    def set(self, key: str, value: Any, ttl_seconds: Optional[int] = None) -> None:
        """Store value with TTL."""
        ttl = ttl_seconds or self.ttl
        expires = time.monotonic() + ttl
        self._memory[key] = (value, expires)
        if self.cache_dir:
            p = self._key_path(key)
            try:
                with open(p, "w", encoding="utf-8") as f:
                    json.dump({"value": value, "expires": time.time() + ttl}, f)
            except OSError as e:
                logger.warning("Cache file write failed for %s: %s", key, e)

    def delete(self, key: str) -> None:
        """Remove key from cache."""
        self._memory.pop(key, None)
        if self.cache_dir:
            self._key_path(key).unlink(missing_ok=True)
