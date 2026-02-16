"""Check if extensions exist on Chrome Web Store (main verification endpoint)."""

from datetime import datetime
from typing import Optional

from src.database.models import ChromeStoreCheckResult
from src.matchers.chrome_store_api import ChromeStoreAPI
from src.database.cache_manager import CacheManager
from src.utils.logger import get_logger
from src.utils.validators import is_chrome_extension_id

logger = get_logger(__name__)


class ChromeStoreChecker:
    """Verifies extension existence on Chrome Web Store."""

    def __init__(self, cache: Optional[CacheManager] = None):
        self.cache = cache or CacheManager(ttl_seconds=3600)
        self._api = ChromeStoreAPI(cache=self.cache)

    async def check(self, extension_id: str) -> ChromeStoreCheckResult:
        """Check single extension; returns exists, status, name if available."""
        if not is_chrome_extension_id(extension_id):
            return ChromeStoreCheckResult(
                extension_id=extension_id,
                exists=False,
                status="invalid_id",
                last_checked=datetime.utcnow(),
            )
        exists = await self._api.exists(extension_id)
        meta = await self._api.get_metadata(extension_id) if exists else None
        return ChromeStoreCheckResult(
            extension_id=extension_id,
            exists=exists,
            name=meta.get("name") if meta else None,
            status="active" if exists else "removed",
            last_checked=datetime.utcnow(),
        )

    async def check_bulk(self, extension_ids: list[str]) -> list[ChromeStoreCheckResult]:
        """Check multiple extensions (used by POST /api/v1/check-chrome-store)."""
        results = []
        for eid in extension_ids:
            try:
                r = await self.check(eid)
                results.append(r)
            except Exception as e:
                logger.warning("Chrome Store check failed for %s: %s", eid, e)
                results.append(
                    ChromeStoreCheckResult(
                        extension_id=eid,
                        exists=False,
                        status="error",
                        last_checked=datetime.utcnow(),
                    )
                )
        return results
