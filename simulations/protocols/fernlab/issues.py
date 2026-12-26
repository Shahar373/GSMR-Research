"""Structured error reporting: every finding has a stable code and a location."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Severity(str, Enum):
    INFO = "info"  # expected and harmless, for example a skipped newer element
    WARNING = "warning"  # recovered; some information was discarded
    ERROR = "error"  # the message cannot be used


@dataclass(frozen=True)
class Issue:
    code: str
    severity: Severity
    path: str
    detail: str
    offset: int | None = None


class FernError(ValueError):
    """Raised when a message cannot be encoded, decoded or reassembled."""

    def __init__(self, issue: Issue):
        super().__init__(f"{issue.code} at {issue.path}: {issue.detail}")
        self.issue = issue


def error(code: str, path: str, detail: str, offset: int | None = None) -> FernError:
    return FernError(Issue(code, Severity.ERROR, path, detail, offset))
