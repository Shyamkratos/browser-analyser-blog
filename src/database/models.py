"""Data models for extension tracking and verification."""

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class ExtensionIdType(str, Enum):
    """Type of extension identifier."""

    CHROME_32CHAR = "chrome_32char"
    FIREFOX_SLUG = "firefox_slug"
    FIREFOX_UUID = "firefox_uuid"
    UNKNOWN = "unknown"


class DataCompleteness(str, Enum):
    """Completeness of extracted extension data."""

    COMPLETE = "complete"
    PARTIAL = "partial"
    MINIMAL = "minimal"


class ExtensionMention(BaseModel):
    """Extension as extracted from a blog/source."""

    extension_id: Optional[str] = None
    extension_id_type: ExtensionIdType = ExtensionIdType.UNKNOWN
    name: str
    browser: Optional[str] = None
    installs: Optional[int] = None
    data_completeness: DataCompleteness = DataCompleteness.MINIMAL
    needs_chrome_id_lookup: bool = False
    needs_firefox_uuid_lookup: bool = False
    campaign: Optional[str] = None
    source_url: Optional[str] = None
    name_match_confidence: Optional[str] = None
    description_keywords: list[str] = Field(default_factory=list)
    search_strategies: list[dict] = Field(default_factory=list)


class ExtensionResult(BaseModel):
    """Single result from a matcher (name + ID + metadata)."""

    extension_id: str
    name: str
    source: str
    confidence: float = 1.0
    metadata: dict = Field(default_factory=dict)


class MatchedExtension(BaseModel):
    """Resolved name-to-ID mapping with confidence."""

    name: str
    extension_id: str
    confidence: float
    sources: list[str] = Field(default_factory=list)
    matched_at: datetime = Field(default_factory=datetime.utcnow)


class ChromeStoreCheckResult(BaseModel):
    """Result of checking extension on Chrome Web Store."""

    extension_id: str
    exists: bool
    name: Optional[str] = None
    status: str  # "active" | "removed" | "unknown"
    last_checked: datetime = Field(default_factory=datetime.utcnow)


class WorkspaceCheckResult(BaseModel):
    """Result of checking extension in a client workspace."""

    extension_id: str
    installed: bool
    name: Optional[str] = None
    user_count: int = 0
    users: list[str] = Field(default_factory=list)
    version: Optional[str] = None


class VerifiedMalicious(BaseModel):
    """Extension verified as malicious with evidence."""

    extension_id: str
    name: Optional[str] = None
    risk_score: Optional[float] = None
    sources: list[str] = Field(default_factory=list)
    verified_at: datetime = Field(default_factory=datetime.utcnow)
    evidence: dict = Field(default_factory=dict)


class ScanReport(BaseModel):
    """Report of a scan run."""

    scan_id: str
    started_at: datetime
    finished_at: Optional[datetime] = None
    urls_scanned: int = 0
    extensions_found: int = 0
    extensions_matched: int = 0
    extensions_verified: int = 0
    errors: list[str] = Field(default_factory=list)
