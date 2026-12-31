"""Remove secrets and personal data from alert text before it leaves the service.

Alert descriptions often contain raw log lines, and log lines contain whatever someone logged.
Runs before anything is sent to the model or written to our own logs.
"""

from __future__ import annotations

import re

from .models import Alert

# Order matters: specific patterns first, so a connection string isn't half-eaten by a generic one.
_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("jwt", re.compile(r"\beyJ[\w-]+\.[\w-]+\.[\w-]+")),
    ("url-credentials", re.compile(r"(?<=://)[^\s:/@]+:[^\s@]+(?=@)")),
    ("bearer", re.compile(r"(?i)(?<=bearer )[\w.~+/=-]{8,}")),
    ("secret", re.compile(r"(?i)(?<=accountkey=)[^;\s]+")),
    (
        "secret",
        re.compile(
            r"(?i)\b(?:password|passwd|pwd|secret|token|api[_-]?key|sig)\b"  # the name, as in api_key
            r"[\"']?\s*[=:]\s*[\"']?"  # = or :, with JSON quotes on either side
            r"[^\s\"';&,]+"  # the value
        ),
    ),
    ("email", re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")),
    ("card", re.compile(r"\b(?:\d[ -]?){13,16}\b")),
]


def redact(text: str) -> str:
    for name, pattern in _PATTERNS:
        text = pattern.sub(f"[{name} removed]", text)
    return text


def redact_alert(alert: Alert) -> Alert:
    return alert.model_copy(
        update={
            "title": redact(alert.title),
            "description": redact(alert.description),
            "resource": redact(alert.resource),
            "labels": {k: redact(v) for k, v in alert.labels.items()},
        }
    )
