"""The tagging rules, loaded from policy.yaml."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml


class InvalidPolicy(ValueError):
    pass


@dataclass(frozen=True)
class TagRule:
    name: str
    allowed: frozenset[str] = frozenset()  # empty means any value
    pattern: re.Pattern[str] | None = None

    def problem(self, tags: dict[str, str]) -> str | None:
        """Return "missing", "invalid", or None when the tag is fine."""
        value = tags.get(self.name, "")
        if not value:
            return "missing"
        if self.allowed and value not in self.allowed:
            return "invalid"
        if self.pattern and not self.pattern.fullmatch(value):
            return "invalid"
        return None


@dataclass(frozen=True)
class Policy:
    rules: tuple[TagRule, ...]
    minimum_coverage: float = 0.9
    exempt_services: frozenset[str] = field(default_factory=frozenset)  # some charges can't carry tags


def load(path: Path) -> Policy:
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if not raw.get("required_tags"):
        raise InvalidPolicy("required_tags is empty, so there is nothing to check")
    rules = []
    for name, options in raw["required_tags"].items():
        options = options or {}
        if unknown := options.keys() - {"allowed", "pattern"}:
            raise InvalidPolicy(f"{name}: unknown option {', '.join(sorted(unknown))}")
        rules.append(
            TagRule(
                name=name.lower(),
                allowed=frozenset(str(v) for v in options.get("allowed", [])),
                pattern=re.compile(options["pattern"]) if "pattern" in options else None,
            )
        )
    return Policy(
        rules=tuple(rules),
        minimum_coverage=float(raw.get("minimum_coverage", 0.9)),
        exempt_services=frozenset(raw.get("exempt_services", [])),
    )
