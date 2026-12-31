"""The data that flows through the service. Start reading here: everything else moves these around."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, Field


class Severity(StrEnum):
    CRITICAL = "critical"
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


class Alert(BaseModel):
    """One alert, in our own shape. Every monitoring tool's format is converted to this at the edge."""

    id: str
    source: str
    title: str
    description: str = ""
    severity: Severity = Severity.WARNING
    resource: str = ""
    labels: dict[str, str] = Field(default_factory=dict)

    def search_text(self) -> str:
        """The words we search runbooks with."""
        return " ".join([self.title, self.description, self.resource, *self.labels.values()])


class Risk(StrEnum):
    READ_ONLY = "read_only"
    CHANGES_STATE = "changes_state"


class Step(BaseModel):
    """One numbered step from a runbook."""

    id: str  # e.g. "diagnose-1"
    text: str
    command: str | None = None
    risk: Risk | None = None  # None when there is no command


class Mode(StrEnum):
    ASSISTED = "assisted"  # the model chose the runbook and ordered the steps
    RUNBOOK_ONLY = "runbook_only"  # the model was off or unavailable, so this is the best-matching runbook
    NO_MATCH = "no_match"  # nothing relevant found: a person needs to look


class Candidate(BaseModel):
    runbook_id: str
    title: str
    score: float


class Triage(BaseModel):
    """What the on-call engineer receives."""

    alert_id: str
    mode: Mode
    summary: str
    runbook_id: str | None = None
    likely_causes: list[str] = Field(default_factory=list)
    steps: list[Step] = Field(default_factory=list)
    escalate_when: str = ""
    candidates: list[Candidate] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
