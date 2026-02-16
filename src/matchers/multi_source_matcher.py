"""Aggregates all matchers and returns best name-to-ID match with confidence."""

from typing import Optional

from src.database.models import ExtensionResult, MatchedExtension
from src.matchers.crxcavator_matcher import CRXcavatorMatcher
from src.matchers.algolia_matcher import AlgoliaMatcher
from src.matchers.chrome_store_api import ChromeStoreAPI
from src.matchers.hexacorn_matcher import HexacornMatcher
from src.database.cache_manager import CacheManager
from src.utils.logger import get_logger

logger = get_logger(__name__)


class MultiSourceMatcher:
    """
    Orchestrates CRXcavator -> Algolia -> Chrome Store -> Hexacorn
    and returns aggregated match with confidence score.
    """

    def __init__(self, cache: Optional[CacheManager] = None):
        self.cache = cache or CacheManager(ttl_seconds=86400)
        self.crxcavator = CRXcavatorMatcher(cache=self.cache)
        self.algolia = AlgoliaMatcher(cache=self.cache)
        self.chrome_store = ChromeStoreAPI(cache=self.cache)
        self.hexacorn = HexacornMatcher()

    async def match_extension(self, name: str) -> Optional[MatchedExtension]:
        """
        Resolve extension name to ID using all sources.
        Returns best match with confidence, or None.
        """
        all_results: list[ExtensionResult] = []

        # 1. CRXcavator (primary)
        try:
            r = await self.crxcavator.search_by_name(name)
            for x in r:
                x.metadata["source_priority"] = 1
            all_results.extend(r)
        except Exception as e:
            logger.warning("CRXcavator match failed for %s: %s", name, e)

        # 2. Algolia
        try:
            r = await self.algolia.search_extension(name)
            for x in r:
                x.metadata["source_priority"] = 2
            all_results.extend(r)
        except Exception as e:
            logger.warning("Algolia match failed for %s: %s", name, e)

        # 3. Chrome Web Store search
        try:
            r = await self.chrome_store.search_by_name(name)
            for x in r:
                x.metadata["source_priority"] = 3
            all_results.extend(r)
        except Exception as e:
            logger.warning("Chrome Store match failed for %s: %s", name, e)

        # 4. Hexacorn (historical)
        try:
            r = self.hexacorn.search_by_name(name)
            for x in r:
                x.metadata["source_priority"] = 4
            all_results.extend(r)
        except Exception as e:
            logger.warning("Hexacorn match failed for %s: %s", name, e)

        if not all_results:
            return None

        best = self._resolve_conflicts(all_results, name)
        if not best:
            return None
        confidence = self._get_confidence_score(all_results, best, name)
        sources = list({r.source for r in all_results if r.extension_id == best.extension_id})
        return MatchedExtension(
            name=name,
            extension_id=best.extension_id,
            confidence=confidence,
            sources=sources,
        )

    def _resolve_conflicts(
        self, results: list[ExtensionResult], query_name: str
    ) -> Optional[ExtensionResult]:
        """Pick best result: same ID from multiple sources > higher priority source > higher confidence."""
        by_id: dict[str, list[ExtensionResult]] = {}
        for r in results:
            by_id.setdefault(r.extension_id, []).append(r)
        # Prefer ID that appears in multiple sources
        best_id = None
        best_count = 0
        best_priority = 999
        best_confidence = 0.0
        for eid, group in by_id.items():
            count = len(group)
            min_priority = min(r.metadata.get("source_priority", 99) for r in group)
            max_conf = max(r.confidence for r in group)
            if count > best_count or (count == best_count and min_priority < best_priority) or (
                count == best_count and min_priority == best_priority and max_conf > best_confidence
            ):
                best_id = eid
                best_count = count
                best_priority = min_priority
                best_confidence = max_conf
        if not best_id:
            return None
        group = by_id[best_id]
        return max(group, key=lambda r: (r.confidence, -r.metadata.get("source_priority", 99)))

    def _get_confidence_score(self, results: list[ExtensionResult], best: ExtensionResult, name: str) -> float:
        """Compute 0-1 confidence from source agreement and priority."""
        same_id = [r for r in results if r.extension_id == best.extension_id]
        n_sources = len(set(r.source for r in same_id))
        # Multiple sources => higher confidence
        if n_sources >= 2:
            return min(0.95, 0.6 + n_sources * 0.1)
        return best.confidence
