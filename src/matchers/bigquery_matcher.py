"""BigQuery matcher placeholder - for Chrome UX or other BigQuery datasets if needed."""

from typing import Optional

from src.database.models import ExtensionResult
from src.utils.logger import get_logger

logger = get_logger(__name__)


class BigQueryMatcher:
    """
    Placeholder for BigQuery-based extension lookup.
    Chrome UX Report and other public datasets can be queried here.
    """

    def __init__(self, project_id: Optional[str] = None):
        import os
        self.project_id = project_id or os.getenv("GOOGLE_CLOUD_PROJECT")
        self._client = None

    async def search_by_name(self, name: str) -> list[ExtensionResult]:
        """Search by name (not implemented for default BigQuery datasets)."""
        logger.debug("BigQuery matcher not configured for extension search")
        return []

    async def get_by_id(self, extension_id: str) -> Optional[dict]:
        """Get extension by ID (not implemented)."""
        return None
