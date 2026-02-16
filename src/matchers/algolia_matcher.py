"""Algolia Chrome Extension database matcher - search by name for ID."""

import os
from typing import Any, Optional

from src.database.models import ExtensionResult
from src.utils.logger import get_logger

logger = get_logger(__name__)


class AlgoliaMatcher:
    """
    Search Chrome extensions by name via Algolia index.
    Requires ALGOLIA_APP_ID, ALGOLIA_API_KEY, and index name.
    """

    def __init__(
        self,
        app_id: Optional[str] = None,
        api_key: Optional[str] = None,
        index_name: str = "extension_data",
        cache=None,
    ):
        self.app_id = app_id or os.getenv("ALGOLIA_APP_ID")
        self.api_key = api_key or os.getenv("ALGOLIA_API_KEY")
        self.index_name = index_name
        self.cache = cache

    def _client(self):
        """Lazy import algoliasearch to avoid hard dependency when not used."""
        try:
            from algoliasearch.search_client import SearchClient
            return SearchClient.create(self.app_id, self.api_key)
        except ImportError:
            logger.warning("algoliasearch not installed; AlgoliaMatcher disabled")
            return None

    async def search_extension(self, query: str) -> list[ExtensionResult]:
        """Search extension by name; returns list of ExtensionResult."""
        cache_key = f"algolia:search:{query}"
        if self.cache:
            cached = self.cache.get(cache_key)
            if cached is not None:
                return [ExtensionResult.model_validate(r) for r in cached]
        if not self.app_id or not self.api_key:
            return []
        client = self._client()
        if not client:
            return []
        try:
            index = client.init_index(self.index_name)
            # Algolia search is sync; run in executor for async
            import asyncio
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: index.search(query, {"hitsPerPage": 10}),
            )
            hits = response.get("hits", [])
            results = []
            for hit in hits:
                ext_id = hit.get("extension_id") or hit.get("objectID") or hit.get("id")
                name = hit.get("name") or hit.get("title") or query
                if ext_id:
                    results.append(
                        ExtensionResult(
                            extension_id=ext_id,
                            name=name,
                            source="algolia",
                            confidence=0.9,
                            metadata=dict(hit),
                        )
                    )
            if self.cache and results:
                self.cache.set(cache_key, [r.model_dump(mode="json") for r in results], ttl_seconds=86400)
            return results
        except Exception as e:
            logger.exception("Algolia search failed for %s: %s", query, e)
            return []

    async def get_extension_by_name(self, name: str) -> Optional[str]:
        """Return first matching extension ID for name, or None."""
        results = await self.search_extension(name)
        return results[0].extension_id if results else None
