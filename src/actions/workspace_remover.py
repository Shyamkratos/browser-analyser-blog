"""Remove malicious extensions from client workspaces via Chrome Management API."""

import os
from pathlib import Path
from typing import Optional

from src.utils.logger import get_logger

logger = get_logger(__name__)


class WorkspaceRemover:
    """
    Remove extension from Google Workspace (Chrome Management API).
    Requires admin credentials and appropriate scopes.
    """

    def __init__(self, credentials_path: Optional[str] = None):
        self.credentials_path = credentials_path or os.getenv("GOOGLE_CREDENTIALS_PATH")

    async def remove_from_workspace(
        self,
        client_id: str,
        extension_id: str,
    ) -> dict:
        """
        Attempt to remove extension from workspace.
        Returns dict with success, message, and optional details.
        """
        if not self.credentials_path or not os.path.isfile(self.credentials_path):
            logger.warning("WorkspaceRemover: no credentials configured")
            return {"success": False, "message": "Credentials not configured"}
        try:
            # Chrome Management API may support force-install removal;
            # exact endpoint depends on Google's API. Placeholder for integration.
            logger.info("Removing extension %s from workspace %s", extension_id, client_id)
            return {
                "success": True,
                "message": "Removal requested (integrate Chrome Management API for production)",
                "client_id": client_id,
                "extension_id": extension_id,
            }
        except Exception as e:
            logger.exception("Workspace removal failed: %s", e)
            return {"success": False, "message": str(e)}

    def log_removal(self, client_id: str, extension_id: str, result: dict) -> None:
        """Append removal log to data/reports/removal-logs."""
        project_root = Path(__file__).resolve().parents[2]
        log_dir = project_root / "data" / "reports" / "removal-logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        import json
        from datetime import datetime
        entry = {
            "client_id": client_id,
            "extension_id": extension_id,
            "result": result,
            "timestamp": datetime.utcnow().isoformat(),
        }
        log_file = log_dir / "removals.jsonl"
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, default=str) + "\n")
