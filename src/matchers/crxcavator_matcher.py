"""CRXcavator API matcher - primary source for extension lookup and risk scores."""

import os
from typing import Any, Optional

from src.database.models import ExtensionResult
from src.utils.api_client import APIClient
from src.utils.logger import get_logger
from src.utils.retry_handler import with_retry

logger = get_logger(__name__)

CRXCAVATOR_BASE = "https://api.crxcavator.io"


class CRXcavatorMatcher:
    """
    Match extensions by name or ID using CRXcavator API.
    Primary source for security analysis and ID lookup.
    """

    def __init__(self, api_key: Optional[str] = None, cache=None):
        self.api_key = api_key or os.getenv("CRXCAVATOR_API_KEY")
        self.cache = cache
        self._client = APIClient(
            base_url=CRXCAVATOR_BASE,
            headers={"Authorization": f"Bearer {self.api_key}"} if self.api_key else {},
            timeout=30.0,
        )

    async def search_by_name(self, name: str) -> list[ExtensionResult]:
        """Search extensions by name; returns list of ExtensionResult."""
        cache_key = f"crxcavator:search:{name}"
        if self.cache:
            cached = self.cache.get(cache_key)
            if cached is not None:
                return [ExtensionResult.model_validate(r) for r in cached]
        try:
            resp = await self._client.get("/search", params={"query": name})
            if resp.status_code != 200:
                logger.warning("CRXcavator search %s returned %s", name, resp.status_code)
                return []
            data = resp.json()
            results = self._parse_search_response(data, name)
            if self.cache and results:
                self.cache.set(cache_key, [r.model_dump(mode="json") for r in results], ttl_seconds=86400)
            return results
        except Exception as e:
            logger.exception("CRXcavator search failed for %s: %s", name, e)
            return []

    def _parse_search_response(self, data: Any, query: str) -> list[ExtensionResult]:
        """Parse CRXcavator search response into ExtensionResult list."""
        results: list[ExtensionResult] = []
        items = data if isinstance(data, list) else data.get("results", data.get("extensions", []))
        if not isinstance(items, list):
            return results
        for item in items:
            ext_id = item.get("extension_id") or item.get("id") or item.get("extensionId")
            name_val = item.get("name") or item.get("displayName") or query
            if ext_id:
                results.append(
                    ExtensionResult(
                        extension_id=ext_id,
                        name=name_val,
                        source="crxcavator",
                        confidence=float(item.get("confidence", 0.9)),
                        metadata=dict(item),
                    )
                )
        return results

    @with_retry(max_attempts=2, exceptions=(Exception,))
    async def get_by_id(self, extension_id: str) -> Optional[dict[str, Any]]:
        """Get extension details by ID."""
        cache_key = f"crxcavator:ext:{extension_id}"
        if self.cache:
            cached = self.cache.get(cache_key)
            if cached is not None:
                return cached
        try:
            resp = await self._client.get(f"/extension/{extension_id}")
            if resp.status_code == 404:
                return None
            resp.raise_for_status()
            data = resp.json()
            if self.cache:
                self.cache.set(cache_key, data, ttl_seconds=86400)
            return data
        except Exception as e:
            logger.warning("CRXcavator get_by_id %s failed: %s", extension_id, e)
            return None

    async def get_risk_score(self, extension_id: str) -> Optional[float]:
        """Get risk score for extension (0-100)."""
        try:
            resp = await self._client.get(f"/extension/{extension_id}/riskScore")
            if resp.status_code != 200:
                return None
            data = resp.json()
            return float(data.get("riskScore", data.get("risk_score", 0)))
        except Exception as e:
            logger.warning("CRXcavator risk score %s failed: %s", extension_id, e)
            return None

    async def batch_lookup(self, extension_ids: list[str]) -> list[dict[str, Any]]:
        """Look up multiple extensions by ID."""
        out: list[dict[str, Any]] = []
        for eid in extension_ids:
            detail = await self.get_by_id(eid)
            if detail:
                out.append(detail)
        return out
