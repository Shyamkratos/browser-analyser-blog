"""Check single extension on Chrome Web Store."""

from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from src.verifiers.chrome_store_checker import ChromeStoreChecker

router = APIRouter(prefix="/check-extension", tags=["check"])


class CheckExtensionRequest(BaseModel):
    extension_id: str


class CheckExtensionResponse(BaseModel):
    extension_id: str
    exists: bool
    name: Optional[str] = None
    status: str
    last_checked: str


@router.post("", response_model=CheckExtensionResponse)
async def check_extension(req: CheckExtensionRequest):
    """Check if a single extension exists on Chrome Web Store."""
    checker = ChromeStoreChecker()
    result = await checker.check(req.extension_id)
    return CheckExtensionResponse(
        extension_id=result.extension_id,
        exists=result.exists,
        name=result.name,
        status=result.status,
        last_checked=result.last_checked.isoformat(),
    )
