"""Chrome Web Store direct lookup and existence check."""

from typing import Any, Optional

import httpx
from src.database.models import ExtensionResult
from src.utils.api_client import APIClient
from src.utils.logger import get_logger
from src.utils.validators import is_chrome_extension_id

logger = get_logger(__name__)

CHROME_WEBSTORE_DETAIL = "https://chrome.google.com/webstore/detail/detail/"
# Item JSON is typically at:
# https://chrome.google.com/webstore/detail/{id} -> we check HTTP status or scrape
CWS_DETAIL_URL = "https://chrome.google.com/webstore/detail/detail/{extension_id}"


class ChromeStoreAPI:
    """
    Check extension existence and fetch metadata via Chrome Web Store.
    Uses direct URL check (no official public API).
    """

    def __init__(self, cache=None, rate_limit_delay: Optional[float] = 0.5):
        import os
        delay = rate_limit_delay if rate_limit_delay is not None else float(os.getenv("CHROME_STORE_DELAY_SECONDS", "0.5"))
        self._client = APIClient(
            base_url="https://chrome.google.com",
            timeout=15.0,
            rate_limit_delay=delay,
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; rv:109.0) Gecko/20100101 Firefox/115.0"},
        )
        self.cache = cache

    def _detail_url(self, extension_id: str) -> str:
        return f"https://chrome.google.com/webstore/detail/detail/{extension_id}"

    async def exists(self, extension_id: str) -> bool:
        """Return True if extension exists on Chrome Web Store (detail page returns 200)."""
        if not is_chrome_extension_id(extension_id):
            return False
        cache_key = f"cws:exists:{extension_id}"
        if self.cache:
            cached = self.cache.get(cache_key)
            if cached is not None:
                return bool(cached)
        try:
            resp = await self._client.get(f"/webstore/detail/detail/{extension_id}")
            # 200 = exists; 404 or redirect to "item not found" = removed
            exists = resp.status_code == 200 and "item-not-found" not in (resp.url or "")
            if self.cache:
                self.cache.set(cache_key, exists, ttl_seconds=3600)
            return exists
        except Exception as e:
            logger.warning("Chrome Store exists check %s failed: %s", extension_id, e)
            return False

    async def get_metadata(self, extension_id: str) -> Optional[dict[str, Any]]:
        """Get extension metadata from store page (basic; full metadata may require parsing HTML)."""
        cache_key = f"cws:meta:{extension_id}"
        if self.cache:
            cached = self.cache.get(cache_key)
            if cached is not None:
                return cached
        try:
            resp = await self._client.get(f"/webstore/detail/detail/{extension_id}")
            if resp.status_code != 200:
                return None
            # Chrome Web Store embeds JSON in script tags; simplified - return minimal metadata
            text = resp.text
            name = None
            if '"name":' in text or "'name':" in text:
                import re
                for m in re.finditer(r'["\']name["\']\s*:\s*["\']([^"\']+)["\']', text):
                    name = m.group(1)
                    break
            meta = {"extension_id": extension_id, "name": name, "exists": True}
            if self.cache:
                self.cache.set(cache_key, meta, ttl_seconds=3600)
            return meta
        except Exception as e:
            logger.warning("Chrome Store metadata %s failed: %s", extension_id, e)
            return None

    async def search_by_name(self, name: str) -> list[ExtensionResult]:
        """Search by name via Web Store search URL; parse first result for ID (best-effort)."""
        import urllib.parse
        query = urllib.parse.quote_plus(name)
        try:
            resp = await self._client.get(f"/webstore/search/{query}")
            if resp.status_code != 200:
                return []
            # Search page lists extensions; IDs are in links /webstore/detail/<name>/<id>
            import re
            ids = re.findall(r"/webstore/detail/[^/]+/([a-z0-9]{32})", resp.text)
            seen = set()
            results = []
            for ext_id in ids:
                if ext_id not in seen:
                    seen.add(ext_id)
                    results.append(
                        ExtensionResult(
                            extension_id=ext_id,
                            name=name,
                            source="chrome_web_store",
                            confidence=0.7,
                            metadata={},
                        )
                    )
            return results[:10]
        except Exception as e:
            logger.warning("Chrome Store search %s failed: %s", name, e)
            return []
