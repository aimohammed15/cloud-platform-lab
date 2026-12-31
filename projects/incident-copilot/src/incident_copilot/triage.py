"""The main flow: redact, search, ask the model, check its answer, and fall back if any of that fails."""

from __future__ import annotations

import logging
import re

from .llm import LLM, LLMUnavailable, Suggestion
from .metrics import Metrics
from .models import Alert, Candidate, Mode, Triage
from .redact import redact_alert
from .retrieval import RunbookIndex
from .runbooks import Runbook

log = logging.getLogger(__name__)

# Free text from the model shouldn't contain anything a tired engineer might paste into a terminal.
_COMMAND_LIKE = re.compile(
    r"`|https?://|\b(?:kubectl|helm|az|aws|terraform|curl|wget|sudo|rm|chmod|bash|sh|powershell)\s+[-\w/]",
    re.IGNORECASE,
)


class Triager:
    def __init__(self, runbooks: list[Runbook], llm: LLM | None, metrics: Metrics) -> None:
        self._index = RunbookIndex(runbooks)
        self._llm = llm
        self._metrics = metrics

    async def triage(self, alert: Alert) -> Triage:
        alert = redact_alert(alert)
        candidates = self._index.search(alert.search_text())

        if not candidates:
            result = _no_match(alert)
        elif self._llm is None:
            result = self._runbook_only(alert, candidates, warning=None)
        else:
            result = await self._assisted(alert, candidates, self._llm)

        self._metrics.triages.labels(mode=result.mode).inc()
        return result

    async def _assisted(self, alert: Alert, candidates: list[Candidate], llm: LLM) -> Triage:
        options = [self._index.runbooks[c.runbook_id] for c in candidates]
        try:
            suggestion = await llm.suggest(alert, options)
        except LLMUnavailable as error:
            self._metrics.llm_calls.labels(result=error.reason).inc()
            log.warning("model unavailable, using the runbook alone", extra={"reason": error.reason})
            return self._runbook_only(alert, candidates, warning=f"AI assist unavailable ({error.reason})")
        self._metrics.llm_calls.labels(result="ok").inc()
        return self._check(alert, candidates, suggestion)

    def _check(self, alert: Alert, candidates: list[Candidate], suggestion: Suggestion) -> Triage:
        """Keep only what can be traced back to a runbook we offered."""
        if suggestion.runbook_id not in {c.runbook_id for c in candidates}:
            self._drop("unknown_runbook")
            return self._runbook_only(alert, candidates, warning="AI answer rejected: it named an unknown runbook")

        runbook = self._index.runbooks[suggestion.runbook_id]
        by_id = {step.id: step for step in runbook.steps}
        warnings = []

        # dict.fromkeys removes repeats while keeping the model's order.
        chosen = list(dict.fromkeys(suggestion.step_ids))
        steps = [by_id[step_id] for step_id in chosen if step_id in by_id]
        if len(steps) < len(chosen):
            self._drop("unknown_step")
            warnings.append("Removed steps that aren't in the runbook")
        if not steps:
            return self._runbook_only(alert, candidates, warning="AI answer rejected: no usable steps")

        causes = [c for c in suggestion.likely_causes if not _COMMAND_LIKE.search(c)]
        if len(causes) < len(suggestion.likely_causes):
            self._drop("command_in_text")
            warnings.append("Removed text that looked like a command or link")

        summary = suggestion.summary
        if _COMMAND_LIKE.search(summary):
            self._drop("command_in_text")
            warnings.append("Replaced a summary that looked like a command or link")
            summary = _plain_summary(alert, runbook)

        return Triage(
            alert_id=alert.id,
            mode=Mode.ASSISTED,
            summary=summary,
            runbook_id=runbook.id,
            likely_causes=causes,
            steps=steps,
            escalate_when=runbook.escalate,
            candidates=candidates,
            warnings=warnings,
        )

    def _runbook_only(self, alert: Alert, candidates: list[Candidate], warning: str | None) -> Triage:
        runbook = self._index.runbooks[candidates[0].runbook_id]
        return Triage(
            alert_id=alert.id,
            mode=Mode.RUNBOOK_ONLY,
            summary=_plain_summary(alert, runbook),
            runbook_id=runbook.id,
            steps=list(runbook.steps),
            escalate_when=runbook.escalate,
            candidates=candidates,
            warnings=[warning] if warning else [],
        )

    def _drop(self, reason: str) -> None:
        self._metrics.guardrail_drops.labels(reason=reason).inc()
        log.warning("model output removed", extra={"reason": reason})


def _plain_summary(alert: Alert, runbook: Runbook) -> str:
    return f"{alert.title}: best match is the runbook “{runbook.title}”."


def _no_match(alert: Alert) -> Triage:
    return Triage(
        alert_id=alert.id,
        mode=Mode.NO_MATCH,
        summary=f"{alert.title}: no runbook covers this alert.",
        escalate_when="Now. Handle this one by hand, then write a runbook for it.",
    )
