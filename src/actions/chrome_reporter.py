"""Report malicious extensions to Chrome Web Store abuse team."""

import os
from pathlib import Path
from typing import Optional

from src.utils.logger import get_logger

logger = get_logger(__name__)


class ChromeReporter:
    """Submit abuse reports for extensions to Chrome Web Store."""

    def __init__(self):
        # Chrome Web Store abuse reporting is typically via form or dedicated flow
        self.report_url = "https://chrome.google.com/webstore/support"

    async def report_extension(
        self,
        extension_id: str,
        reason: str = "malware",
        details: Optional[str] = None,
    ) -> dict:
        """
        Log report intent and return submission info.
        Actual submission may require browser automation or official reporting API.
        """
        project_root = Path(__file__).resolve().parents[2]
        log_dir = project_root / "data" / "reports" / "chrome-store-reports"
        log_dir.mkdir(parents=True, exist_ok=True)
        import json
        from datetime import datetime
        entry = {
            "extension_id": extension_id,
            "reason": reason,
            "details": details,
            "timestamp": datetime.utcnow().isoformat(),
            "submitted_via": "manual_or_automation_placeholder",
        }
        log_file = log_dir / "reports.jsonl"
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, default=str) + "\n")
        logger.info("Report logged for extension %s", extension_id)
        return {
            "extension_id": extension_id,
            "logged": True,
            "message": "Report logged; submit via Chrome Web Store support if needed",
        }
