"""Measure the detector against bills where we know the answers, and against a simpler rule.

Settings were chosen on seeds 0-49. The reported numbers use seeds 1000-1199, which were not looked at while tuning.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, timedelta

from . import anomalies, focus, sample
from .anomalies import Anomaly
from .focus import Charge

TUNING_SEEDS = range(50)
REPORT_SEEDS = range(1000, 1200)

Detector = Callable[[list[Charge]], list[Anomaly]]


@dataclass(frozen=True)
class Result:
    planted: int
    caught: int
    false_alarms: int
    bills: int

    @property
    def recall(self) -> float:
        """Of the real problems, how many did we catch?"""
        return self.caught / self.planted

    @property
    def precision(self) -> float:
        """Of the alerts we raised, how many were real?"""
        raised = self.caught + self.false_alarms
        return self.caught / raised if raised else 1.0


def simple_rule(charges: list[Charge]) -> list[Anomaly]:
    """What most teams start with: alert when a day costs 1.5x the average of the previous seven."""
    daily: dict[tuple[str, str], dict[date, float]] = defaultdict(lambda: defaultdict(float))
    for c in charges:
        daily[c.account, c.service][c.day] += float(c.cost)
    first = min(c.day for c in charges)
    found = []
    for (account, service), series in daily.items():
        for day in sorted(series):
            if (day - first).days < 7:
                continue
            average = sum(series.get(day - timedelta(days=b), 0.0) for b in range(1, 8)) / 7
            if series[day] > 1.5 * average and series[day] - average >= anomalies.MIN_EXTRA_COST:
                found.append(Anomaly(account, service, day, day, series[day], average, 0.0, ""))
    return found


def evaluate(detector: Detector, seeds: range) -> Result:
    planted_total = caught = false_alarms = 0
    for seed in seeds:
        rows, planted = sample.generate(seed)
        alerts = detector(list(focus.parse(rows)))
        planted_total += len(planted)
        caught += sum(any(_overlaps(a, p) for a in alerts) for p in planted)
        false_alarms += sum(not any(_overlaps(a, p) for p in planted) for a in alerts)
    return Result(planted_total, caught, false_alarms, len(seeds))


def _overlaps(alert: Anomaly, problem: sample.Planted) -> bool:
    end = problem.start + timedelta(days=problem.days - 1)
    same_place = (alert.account, alert.service) == (problem.account, problem.service)
    return same_place and alert.start <= end and alert.end >= problem.start
