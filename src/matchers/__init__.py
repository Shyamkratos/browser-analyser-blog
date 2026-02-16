"""Matchers for resolving extension names to IDs from multiple sources."""

from src.matchers.crxcavator_matcher import CRXcavatorMatcher
from src.matchers.algolia_matcher import AlgoliaMatcher
from src.matchers.chrome_store_api import ChromeStoreAPI
from src.matchers.hexacorn_matcher import HexacornMatcher
from src.matchers.multi_source_matcher import MultiSourceMatcher

__all__ = [
    "CRXcavatorMatcher",
    "AlgoliaMatcher",
    "ChromeStoreAPI",
    "HexacornMatcher",
    "MultiSourceMatcher",
]
