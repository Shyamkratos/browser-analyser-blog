"""Hexacorn Chrome extension database - historical name-to-ID mapping (local CSV/JSON)."""

from pathlib import Path
from typing import Optional

from src.database.models import ExtensionResult
from src.utils.logger import get_logger
from src.utils.validators import is_chrome_extension_id

logger = get_logger(__name__)


class HexacornMatcher:
    """
    Match extension names to IDs using Hexacorn database (340K+ extensions).
    Download from: https://www.hexacorn.com/blog/2021/12/24/mapping-chrome-extension-ids-to-their-names/
    Expects local file: data/hexacorn/extension_mapping.csv or .json with id,name columns.
    """

    def __init__(self, data_path: Optional[Path] = None):
        project_root = Path(__file__).resolve().parents[2]
        self.data_path = data_path or project_root / "data" / "hexacorn" / "extension_mapping.csv"
        self._by_id: dict[str, str] = {}
        self._by_name_lower: dict[str, list[tuple[str, str]]] = {}
        self._loaded = False

    def load_database(self) -> bool:
        """Load Hexacorn CSV or JSON into memory. Returns True if loaded."""
        if self._loaded:
            return True
        if not self.data_path.exists():
            logger.warning("Hexacorn data not found at %s", self.data_path)
            return False
        try:
            if self.data_path.suffix.lower() == ".json":
                self._load_json()
            else:
                self._load_csv()
            self._loaded = True
            logger.info("Hexacorn database loaded: %s IDs", len(self._by_id))
            return True
        except Exception as e:
            logger.exception("Failed to load Hexacorn database: %s", e)
            return False

    def _load_csv(self) -> None:
        import csv
        with open(self.data_path, encoding="utf-8", errors="replace") as f:
            reader = csv.DictReader(f)
            for row in reader:
                ext_id = (row.get("id") or row.get("extension_id") or row.get("ID", "")).strip()
                name = (row.get("name") or row.get("Name") or row.get("extension_name", "")).strip()
                if ext_id and is_chrome_extension_id(ext_id) and name:
                    self._by_id[ext_id] = name
                    key = name.lower()
                    if key not in self._by_name_lower:
                        self._by_name_lower[key] = []
                    self._by_name_lower[key].append((ext_id, name))

    def _load_json(self) -> None:
        import json
        with open(self.data_path, encoding="utf-8") as f:
            data = json.load(f)
        items = data if isinstance(data, list) else data.get("extensions", data.get("data", []))
        for item in items:
            if isinstance(item, dict):
                ext_id = (item.get("id") or item.get("extension_id") or "").strip()
                name = (item.get("name") or item.get("extension_name") or "").strip()
            else:
                continue
            if ext_id and is_chrome_extension_id(ext_id) and name:
                self._by_id[ext_id] = name
                key = name.lower()
                if key not in self._by_name_lower:
                    self._by_name_lower[key] = []
                self._by_name_lower[key].append((ext_id, name))

    def search_by_name(self, name: str) -> list[ExtensionResult]:
        """Search by exact or lowercase name. Returns list of ExtensionResult."""
        if not self._loaded and not self.load_database():
            return []
        key = name.strip().lower()
        if key in self._by_name_lower:
            return [
                ExtensionResult(extension_id=eid, name=nm, source="hexacorn", confidence=1.0, metadata={})
                for eid, nm in self._by_name_lower[key]
            ]
        # Fuzzy: any key that contains query or query contains key
        results = []
        for db_name_lower, pairs in self._by_name_lower.items():
            if key in db_name_lower or db_name_lower in key:
                for eid, nm in pairs:
                    results.append(
                        ExtensionResult(extension_id=eid, name=nm, source="hexacorn", confidence=0.8, metadata={})
                    )
        return results[:20]

    def search_by_id(self, extension_id: str) -> Optional[str]:
        """Return extension name for ID, or None."""
        if not self._loaded and not self.load_database():
            return None
        return self._by_id.get(extension_id.strip().lower())
