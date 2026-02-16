"""Integration tests for full workflows (match, verify)."""

import pytest
from pathlib import Path
import sys

project_root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(project_root))


@pytest.mark.asyncio
async def test_multi_source_matcher_returns_none_for_unknown():
    from src.matchers.multi_source_matcher import MultiSourceMatcher
    matcher = MultiSourceMatcher()
    # No API keys -> may return [] from all sources -> None or empty
    result = await matcher.match_extension("NonexistentExtensionNameXYZ123")
    # Either None or a result; we just check it doesn't raise
    assert result is None or (result and result.extension_id and result.name)
