"""E2E test placeholder - run full pipeline with mocked external services."""

import pytest
from pathlib import Path
import sys

project_root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(project_root))


def test_imports():
    """Ensure all main modules are importable."""
    from src.collectors import BlogCollector, ContentScraper, AIAgentScraper
    from src.matchers import CRXcavatorMatcher, MultiSourceMatcher
    from src.verifiers import ChromeStoreChecker, WorkspaceChecker
    from src.actions import WorkspaceRemover, ChromeReporter, NotificationService
    from api.main import app
    assert app is not None
