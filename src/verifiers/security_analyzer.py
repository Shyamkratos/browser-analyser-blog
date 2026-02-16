"""Analyze extension security using CRXcavator risk scores and other signals."""

from typing import Optional

from src.database.models import VerifiedMalicious
from src.matchers.crxcavator_matcher import CRXcavatorMatcher
from src.utils.logger import get_logger

logger = get_logger(__name__)


class SecurityAnalyzer:
    """Aggregates risk score and evidence for verified malicious list."""

    def __init__(self, crxcavator: Optional[CRXcavatorMatcher] = None):
        self.crxcavator = crxcavator or CRXcavatorMatcher()

    async def analyze(self, extension_id: str, name: Optional[str] = None) -> VerifiedMalicious:
        """Build VerifiedMalicious with risk score and sources."""
        risk_score = await self.crxcavator.get_risk_score(extension_id)
        details = await self.crxcavator.get_by_id(extension_id)
        sources = ["crxcavator"]
        evidence = {}
        if details:
            evidence["crxcavator_details"] = {
                k: v for k, v in details.items()
                if k in ("permissions", "vulnerabilities", "riskScore", "risk_score")
            }
        return VerifiedMalicious(
            extension_id=extension_id,
            name=name or (details.get("name") if details else None),
            risk_score=float(risk_score) if risk_score is not None else None,
            sources=sources,
            evidence=evidence,
        )
