"""Measure how often we find the right runbook, on alerts with known answers.

The alerts are split in two. "dev" is for tuning (field weights, MIN_SCORE). "test" is only for
reporting: tuning against it would make the numbers look better than they really are.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .models import Alert
from .retrieval import FIELD_WEIGHTS, MIN_SCORE, RunbookIndex
from .runbooks import Runbook


@dataclass(frozen=True)
class Case:
    alert: Alert
    split: str
    expected: str | None  # None means no runbook covers this, and saying so is the right answer


@dataclass(frozen=True)
class Scores:
    hit_at_1: float  # right runbook ranked first
    hit_at_3: float  # right runbook somewhere in the top three
    abstain: float  # correctly said "no match" when nothing fits
    misses: tuple[str, ...]


def load_cases(path: Path) -> list[Case]:
    cases = []
    for line in path.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        split, expected = row.pop("split"), row.pop("expected")
        cases.append(Case(alert=Alert(source="eval", **row), split=split, expected=expected))
    return cases


def score(index: RunbookIndex, cases: list[Case], min_score: float = MIN_SCORE) -> Scores:
    first = top_three = abstained = 0
    misses = []
    covered = [c for c in cases if c.expected]
    uncovered = [c for c in cases if not c.expected]

    for case in covered:
        found = [c.runbook_id for c in index.search(case.alert.search_text(), min_score=min_score)]
        first += found[:1] == [case.expected]
        top_three += case.expected in found
        if found[:1] != [case.expected]:
            misses.append(f"{case.alert.title!r}: wanted {case.expected}, got {found[0] if found else 'no match'}")

    for case in uncovered:
        found = [c.runbook_id for c in index.search(case.alert.search_text(), min_score=min_score)]
        abstained += not found
        if found:
            misses.append(f"{case.alert.title!r}: wanted no match, got {found[0]}")

    return Scores(
        hit_at_1=first / len(covered),
        hit_at_3=top_three / len(covered),
        abstain=abstained / len(uncovered),
        misses=tuple(misses),
    )


def compare(runbooks: list[Runbook], cases: list[Case]) -> dict[str, Scores]:
    """Score the shipped search against simpler versions, to show each part earns its place."""
    variants = {
        "body text only, no threshold": (RunbookIndex(runbooks, {"body": 1}), 0.0),
        "with field weights": (RunbookIndex(runbooks, FIELD_WEIGHTS), 0.0),
        "with field weights and threshold (shipped)": (RunbookIndex(runbooks, FIELD_WEIGHTS), MIN_SCORE),
    }
    return {name: score(index, cases, minimum) for name, (index, minimum) in variants.items()}
