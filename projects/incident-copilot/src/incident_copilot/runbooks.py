"""Load runbooks from Markdown and turn them into steps.

A runbook is written for people. This module gives it just enough structure for code to use, and
refuses to load one that is incomplete, so a bad runbook fails in CI rather than at 3 a.m.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import yaml

from .models import Risk, Step

REQUIRED_SECTIONS = ("Symptoms", "Diagnose", "Fix", "Escalate")

# Commands we are sure only read. Anything not listed is treated as changing state.
# Getting that wrong in this direction costs an extra confirmation. The other direction causes outages.
_READ_ONLY = re.compile(
    r"^(?:"
    r"kubectl (?:get|describe|logs|top|events|explain|rollout (?:history|status)|auth can-i)\b"
    r"|az (?:[a-z-]+ )+(?:show|list|show-tags|check-acr)(?=\s|$)"
    r"|openssl (?:s_client|x509)\b"
    r"|(?:dig|nslookup)\b"
    r")"
)
_PLACEHOLDER = re.compile(r"<[a-z][a-z-]*>")  # <pod>, <client-id>
_SHELL_OPERATORS = re.compile(r"[|;&`>]|\$\(")


class InvalidRunbook(ValueError):
    pass


@dataclass(frozen=True)
class Runbook:
    id: str
    title: str
    keywords: tuple[str, ...]
    symptoms: str
    body: str
    steps: tuple[Step, ...]
    escalate: str


def classify(command: str) -> Risk:
    """Decide whether a command only reads. Chained or redirected commands never count as read-only."""
    without_placeholders = _PLACEHOLDER.sub("x", command)
    if _SHELL_OPERATORS.search(without_placeholders) or not _READ_ONLY.match(command):
        return Risk.CHANGES_STATE
    return Risk.READ_ONLY


def load(directory: Path) -> list[Runbook]:
    runbooks = [parse(path.read_text(encoding="utf-8"), path.stem) for path in sorted(directory.glob("*.md"))]
    if not runbooks:
        raise InvalidRunbook(f"no runbooks found in {directory}")
    return runbooks


def parse(text: str, name: str) -> Runbook:
    match = re.match(r"^---\n(.*?)\n---\n(.*)$", text, flags=re.DOTALL)
    if not match:
        raise InvalidRunbook(f"{name}: missing the front matter block")
    meta = yaml.safe_load(match.group(1))
    if meta.get("id") != name:
        raise InvalidRunbook(f"{name}: id {meta.get('id')!r} must match the file name")

    # re.split with a capture group returns [before, heading, body, heading, body, ...]
    parts = re.split(r"^## (.+)$", match.group(2), flags=re.MULTILINE)
    sections = {heading.strip(): body.strip() for heading, body in zip(parts[1::2], parts[2::2], strict=True)}
    missing = [s for s in REQUIRED_SECTIONS if not sections.get(s)]
    if missing:
        raise InvalidRunbook(f"{name}: missing or empty sections: {', '.join(missing)}")

    diagnose = _parse_steps(sections["Diagnose"], "diagnose")
    fix = _parse_steps(sections["Fix"], "fix")
    if not diagnose or not fix:
        raise InvalidRunbook(f"{name}: Diagnose and Fix each need at least one numbered step")
    for step in diagnose:
        if step.risk is Risk.CHANGES_STATE:
            raise InvalidRunbook(f"{name}: {step.id} changes state, so it belongs under Fix: {step.command}")

    return Runbook(
        id=name,
        title=meta["title"],
        keywords=tuple(str(k) for k in meta["keywords"]),
        symptoms=sections["Symptoms"],
        body=match.group(2),
        steps=(*diagnose, *fix),
        escalate=sections["Escalate"],
    )


def _parse_steps(section: str, prefix: str) -> list[Step]:
    steps = []
    for number, block in enumerate(re.split(r"^\d+\.\s+", section, flags=re.MULTILINE)[1:], start=1):
        code = re.search(r"```bash\n(.*?)```", block, flags=re.DOTALL)
        command = " ".join(line.strip() for line in code.group(1).strip().splitlines()) if code else None
        text = re.sub(r"```bash\n.*?```", "", block, flags=re.DOTALL)
        steps.append(
            Step(
                id=f"{prefix}-{number}",
                text=" ".join(text.split()),
                command=command,
                risk=classify(command) if command else None,
            )
        )
    return steps
