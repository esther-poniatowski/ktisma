"""Messages that the use-cases return to their caller, in place of printing them."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class DiagnosticLevel(Enum):
    """Severity of a diagnostic, from information to error."""

    INFO = "info"
    WARNING = "warning"
    ERROR = "error"


@dataclass(frozen=True)
class Diagnostic:
    """One message for the user.

    ``code`` identifies the kind of the message for a program, and ``evidence`` lists the
    observations that support it.
    """

    level: DiagnosticLevel
    component: str
    code: str
    message: str
    evidence: Optional[list[str]] = field(default=None)

    def to_dict(self) -> dict[str, object]:
        """Return the JSON form of the diagnostic, without ``evidence`` when there is none."""
        result: dict[str, object] = {
            "level": self.level.value,
            "component": self.component,
            "code": self.code,
            "message": self.message,
        }
        if self.evidence is not None:
            result["evidence"] = self.evidence
        return result
