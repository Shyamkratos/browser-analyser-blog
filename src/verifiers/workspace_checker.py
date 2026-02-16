"""Check if extensions are installed in client workspaces (Chrome Management API)."""

import os
from typing import Optional

from src.database.models import WorkspaceCheckResult
from src.utils.logger import get_logger
from src.utils.validators import is_chrome_extension_id

logger = get_logger(__name__)

CHROME_MANAGEMENT_BASE = "https://chromemanagement.googleapis.com/v1"


class WorkspaceChecker:
    """
    Check extension presence in Google Workspace via Chrome Management API.
    Requires GOOGLE_CREDENTIALS_PATH and customer_id (client_id).
    """

    def __init__(self, credentials_path: Optional[str] = None):
        self.credentials_path = credentials_path or os.getenv("GOOGLE_CREDENTIALS_PATH")
        self._client = None

    def _get_client(self):
        """Lazy Google API client with credentials."""
        if self._client is not None:
            return self._client
        if not self.credentials_path or not os.path.isfile(self.credentials_path):
            logger.warning("Google credentials not found; WorkspaceChecker disabled")
            return None
        try:
            from google.oauth2 import service_account
            from googleapiclient.discovery import build
            scopes = ["https://www.googleapis.com/auth/chrome.management.reports.readonly"]
            creds = service_account.Credentials.from_service_account_file(
                self.credentials_path, scopes=scopes
            )
            self._client = build("chromemanagement", "v1", credentials=creds)
            return self._client
        except Exception as e:
            logger.exception("Failed to build Chrome Management client: %s", e)
            return None

    async def check_workspace(
        self,
        client_id: str,
        extension_ids: list[str],
    ) -> list[WorkspaceCheckResult]:
        """
        Check which of extension_ids are installed in the given customer (client) workspace.
        Returns list of WorkspaceCheckResult (one per extension_id).
        """
        results = []
        for eid in extension_ids:
            if not is_chrome_extension_id(eid):
                results.append(
                    WorkspaceCheckResult(extension_id=eid, installed=False)
                )
                continue
            installed, name, version, users = await self._query_installed(
                client_id, eid
            )
            results.append(
                WorkspaceCheckResult(
                    extension_id=eid,
                    installed=installed,
                    name=name,
                    user_count=len(users),
                    users=users[:100],  # Cap list
                    version=version,
                )
            )
        return results

    async def _query_installed(
        self, customer_id: str, extension_id: str
    ) -> tuple[bool, Optional[str], Optional[str], list[str]]:
        """Query Chrome Management API for app installs; return (installed, name, version, users)."""
        client = self._get_client()
        if not client:
            return False, None, None, []
        try:
            import asyncio

            def _sync():
                # Chrome Management API: countChromeAppRequests or list app instances
                resource = f"customers/{customer_id}"
                # Try to get installed app counts; filter by extension_id in app_id
                result = client.customers().reports().countChromeAppRequests(
                    customer=resource,
                )
                return result.execute()

            loop = asyncio.get_event_loop()
            resp = await loop.run_in_executor(None, _sync)
            installed = False
            name = None
            version = None
            users: list[str] = []
            for record in resp.get("records", []):
                app_id = record.get("appId") or record.get("id", "")
                if extension_id in str(app_id):
                    installed = True
                    name = record.get("displayName") or record.get("name")
                    version = record.get("version") or record.get("revisionId")
                    users = record.get("userEmails", record.get("users", []))[:100]
                    break
            return installed, name, version, users
        except Exception as e:
            logger.warning("Chrome Management API query failed: %s", e)
            return False, None, None, []
