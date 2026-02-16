"""Generate and list reports."""

from pathlib import Path
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter(prefix="/reports", tags=["reports"])


class ReportSummary(BaseModel):
    scan_id: str
    started_at: str
    urls_scanned: int
    extensions_found: int
    extensions_matched: int
    extensions_verified: int


@router.get("/scans", response_model=list[ReportSummary])
async def list_scan_reports():
    """List available scan reports from data/reports/scan-reports."""
    project_root = Path(__file__).resolve().parents[2]
    reports_dir = project_root / "data" / "reports" / "scan-reports"
    if not reports_dir.exists():
        return []
    out = []
    import json
    for path in reports_dir.glob("*.json"):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            out.append(
                ReportSummary(
                    scan_id=data.get("scan_id", path.stem),
                    started_at=data.get("started_at", ""),
                    urls_scanned=data.get("urls_scanned", 0),
                    extensions_found=data.get("extensions_found", 0),
                    extensions_matched=data.get("extensions_matched", 0),
                    extensions_verified=data.get("extensions_verified", 0),
                )
            )
        except Exception:
            continue
    return sorted(out, key=lambda x: x.started_at, reverse=True)[:50]
