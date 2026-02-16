"""API endpoints."""

from api.endpoints.check_extension import router as check_extension_router  # noqa: I001
from api.endpoints.bulk_check import router as bulk_check_router
from api.endpoints.workspace_scan import router as workspace_scan_router
from api.endpoints.reports import router as reports_router

__all__ = [
    "check_extension_router",
    "bulk_check_router",
    "workspace_scan_router",
    "reports_router",
]
