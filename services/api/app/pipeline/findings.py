from dataclasses import dataclass, field
from typing import Any

from app.models.enums import Severity


@dataclass(frozen=True)
class Finding:
    """One check result. Every stage returns these; the service stores them as check_result."""

    stage: str
    rule_id: str
    rule_version: str
    outcome: str
    severity: Severity
    message: str
    evidence: dict[str, Any] = field(default_factory=dict)

    @property
    def is_flag(self) -> bool:
        return self.severity is not Severity.INFO
