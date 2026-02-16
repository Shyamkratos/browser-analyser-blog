"""Bulk check extensions on Chrome Web Store - main endpoint POST /api/v1/check-chrome-store."""

from datetime import datetime
from typing import Optional

from fastapi import APIRouter
from pydantic import BaseModel, Field

from src.verifiers.chrome_store_checker import ChromeStoreChecker

router = APIRouter(prefix="/check-chrome-store", tags=["check"])


class CheckChromeStoreRequest(BaseModel):
    extension_ids: list[str] = Field(..., min_length=1, max_length=500)


class SingleResult(BaseModel):
    extension_id: str
    exists: bool
    name: Optional[str] = None
    status: str
    last_checked: str


class CheckChromeStoreResponse(BaseModel):
    results: list[SingleResult]
    total: int
    checked: int
    exists_count: int
    removed_count: int


@router.post("", response_model=CheckChromeStoreResponse)
async def check_chrome_store(req: CheckChromeStoreRequest):
    """
    Check if extensions exist on Chrome Web Store.
    Returns per-extension exists/status and aggregate counts.
    """
    checker = ChromeStoreChecker()
    results = await checker.check_bulk(req.extension_ids)
    out = [
        SingleResult(
            extension_id=r.extension_id,
            exists=r.exists,
            name=r.name,
            status=r.status,
            last_checked=r.last_checked.isoformat(),
        )
        for r in results
    ]
    exists_count = sum(1 for r in results if r.exists)
    removed_count = sum(1 for r in results if r.status == "removed")
    return CheckChromeStoreResponse(
        results=out,
        total=len(req.extension_ids),
        checked=len(results),
        exists_count=exists_count,
        removed_count=removed_count,
    )
