"""Data validation for extension IDs and names."""

import re
from typing import Optional

# Chrome/Edge extension IDs are 32 lowercase alphanumeric characters [a-z0-9]
CHROME_EXTENSION_ID_PATTERN = re.compile(r"^[a-z0-9]{32}$")

# Firefox UUID format
FIREFOX_UUID_PATTERN = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$",
    re.IGNORECASE,
)


def is_chrome_extension_id(value: Optional[str]) -> bool:
    """Return True if value is a valid Chrome/Edge 32-char extension ID."""
    if not value or len(value) != 32:
        return False
    return bool(CHROME_EXTENSION_ID_PATTERN.match(value))


def is_firefox_uuid(value: Optional[str]) -> bool:
    """Return True if value is a valid Firefox add-on UUID."""
    if not value:
        return False
    return bool(FIREFOX_UUID_PATTERN.match(value))


def is_valid_extension_id(value: Optional[str]) -> bool:
    """Return True if value is a known extension ID format (Chrome or Firefox UUID)."""
    return is_chrome_extension_id(value) or is_firefox_uuid(value)


def normalize_chrome_id(raw: Optional[str]) -> Optional[str]:
    """Normalize Chrome extension ID to 32 lowercase chars; return None if invalid."""
    if not raw:
        return None
    s = raw.strip().lower()
    if len(s) == 32 and all(c in "abcdefghijklmnopqrstuvwxyz0123456789" for c in s):
        return s
    return None
