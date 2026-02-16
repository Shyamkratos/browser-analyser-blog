"""Database operations for extension and scan data."""

import json
from pathlib import Path
from typing import Any, List, Optional, Union

from src.database.models import (
    ExtensionMention,
    MatchedExtension,
    VerifiedMalicious,
    ScanReport,
)
from src.utils.logger import get_logger

logger = get_logger(__name__)


class DBManager:
    """
    Manages persistence for extension data.
    Uses file-based JSON storage by default; can be extended for PostgreSQL.
    """

    def __init__(self, data_dir: Optional[Path] = None):
        self.data_dir = data_dir or Path(__file__).resolve().parents[2] / "data" / "processed"
        self.data_dir.mkdir(parents=True, exist_ok=True)

    def _path(self, name: str) -> Path:
        return self.data_dir / name

    def load_json(self, name: str) -> Union[List[dict], dict]:
        """Load a JSON file from processed data dir."""
        p = self._path(name)
        if not p.exists():
            return [] if "extension" in name or "matched" in name or "verified" in name else {}
        with open(p, encoding="utf-8") as f:
            return json.load(f)

    def save_json(self, name: str, data: Union[List[dict], dict]) -> None:
        """Save data to a JSON file in processed data dir."""
        p = self._path(name)
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, default=str)

    def save_extension_mentions(self, mentions: list[ExtensionMention]) -> None:
        """Append or replace extension mentions."""
        existing = self.load_json("extension-mentions.json")
        if not isinstance(existing, list):
            existing = []
        new = existing + [m.model_dump(mode="json") for m in mentions]
        self.save_json("extension-mentions.json", new)

    def save_matched_extensions(self, matched: list[MatchedExtension]) -> None:
        """Save name-to-ID matched extensions."""
        data = [m.model_dump(mode="json") for m in matched]
        self.save_json("matched-extensions.json", data)

    def load_matched_extensions(self) -> list[MatchedExtension]:
        """Load matched extensions from disk."""
        data = self.load_json("matched-extensions.json")
        if not isinstance(data, list):
            return []
        return [MatchedExtension.model_validate(d) for d in data]

    def save_verified_malicious(self, verified: list[VerifiedMalicious]) -> None:
        """Save verified malicious extensions."""
        data = [v.model_dump(mode="json") for v in verified]
        self.save_json("verified-malicious.json", data)

    def load_verified_malicious(self) -> list[VerifiedMalicious]:
        """Load verified malicious list."""
        data = self.load_json("verified-malicious.json")
        if not isinstance(data, list):
            return []
        return [VerifiedMalicious.model_validate(d) for d in data]

    def save_scan_report(self, report: ScanReport) -> None:
        """Save a scan report."""
        reports_dir = self.data_dir.parent / "reports" / "scan-reports"
        reports_dir.mkdir(parents=True, exist_ok=True)
        path = reports_dir / f"{report.scan_id}.json"
        with open(path, "w", encoding="utf-8") as f:
            json.dump(report.model_dump(mode="json"), f, indent=2, default=str)
