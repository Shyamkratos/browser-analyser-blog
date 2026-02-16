"""Check client workspace for installed extensions - POST /api/v1/check-workspace."""

from typing import Optional

from fastapi import APIRouter
from pydantic import BaseModel, Field

from src.verifiers.workspace_checker import WorkspaceChecker

router = APIRouter(prefix="/check-workspace", tags=["workspace"])


class CheckWorkspaceRequest(BaseModel):
    client_id: str = Field(..., description="Chrome Management API customer ID")
    extension_ids: list[str] = Field(..., min_length=1, max_length=500)


class WorkspaceSingleResult(BaseModel):
    extension_id: str
    installed: bool
    name: Optional[str] = None
    user_count: int = 0
    users: list = Field(default_factory=list)
    version: Optional[str] = None


class CheckWorkspaceResponse(BaseModel):
    client_id: str
    results: list[WorkspaceSingleResult]
    total_checked: int
    installed_count: int
    total_affected_users: int


@router.post("", response_model=CheckWorkspaceResponse)
async def check_workspace(req: CheckWorkspaceRequest):
    """
    Check which of the given extension_ids are installed in the client workspace.
    Uses Chrome Management API (requires Google credentials and customer ID).
    """
    checker = WorkspaceChecker()
    results = await checker.check_workspace(req.client_id, req.extension_ids)
    out = [
        WorkspaceSingleResult(
            extension_id=r.extension_id,
            installed=r.installed,
            name=r.name,
            user_count=r.user_count,
            users=r.users,
            version=r.version,
        )
        for r in results
    ]
    installed_count = sum(1 for r in results if r.installed)
    total_affected_users = sum(r.user_count for r in results)
    return CheckWorkspaceResponse(
        client_id=req.client_id,
        results=out,
        total_checked=len(results),
        installed_count=installed_count,
        total_affected_users=total_affected_users,
    )
