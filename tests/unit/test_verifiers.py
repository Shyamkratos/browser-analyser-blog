"""Unit tests for verifiers."""

import pytest
from src.database.models import ChromeStoreCheckResult, WorkspaceCheckResult
from src.utils.validators import is_chrome_extension_id


def test_chrome_store_check_result_model():
    r = ChromeStoreCheckResult(
        extension_id="a" * 32,
        exists=True,
        name="Test",
        status="active",
    )
    assert r.extension_id == "a" * 32
    assert r.exists is True
    assert r.status == "active"


def test_workspace_check_result_model():
    r = WorkspaceCheckResult(
        extension_id="b" * 32,
        installed=True,
        user_count=5,
        users=["u1@x.com", "u2@x.com"],
    )
    assert r.installed is True
    assert r.user_count == 5
    assert len(r.users) == 2
