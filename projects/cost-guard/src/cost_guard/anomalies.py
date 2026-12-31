"""Flag days when a service cost far more than it normally does.

For each service in each account, compare a day with the last 20 days of the same kind (workday or weekend).
"Normal" is the median, and "how much it usually varies" is the median absolute
deviation (MAD). Medians ignore outliers, so one bad day doesn't teach the detector that bad days are normal.
"""

from __future__ import annotations

import statistics
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta

from .focus import Charge

HISTORY = 20  # comparable days to look at
MIN_HISTORY = 6  # fewer than this and we don't judge

# Both must be true. The first asks "is it unusual?", the second "is it worth anyone's time?".
MIN_SCORE = 5.0
MIN_EXTRA_COST = 25.0

# Makes the MAD comparable to a standard deviation for bell-curve data.
MAD_TO_SIGMA = 1.4826

Series = dict[date, float]


@dataclass(frozen=True)
class Anomaly:
    account: str
    service: str
    start: date
    end: date
    actual: float
    expected: float
    score: float  # how many "usual variations" above normal, on the worst day
    top_resource: str

    @property
    def extra(self) -> float:
        return self.actual - self.expected


def detect(charges: list[Charge], min_score: float = MIN_SCORE, min_extra: float = MIN_EXTRA_COST) -> list[Anomaly]:
    if not charges:
        return []
    daily: dict[tuple[str, str], Series] = defaultdict(lambda: defaultdict(float))
    for charge in charges:
        daily[charge.account, charge.service][charge.day] += float(charge.cost)
    first, last = min(c.day for c in charges), max(c.day for c in charges)

    found = []
    for (account, service), series in daily.items():
        flagged: list[tuple[date, float, float]] = []
        day = first
        while day <= last:
            if judged := _judge(series, day, first, flagged_days={f[0] for f in flagged}):
                expected, score = judged
                if score >= min_score and series.get(day, 0.0) - expected >= min_extra:
                    flagged.append((day, expected, score))
            day += timedelta(days=1)
        for group in _join_consecutive(flagged):
            start, end = group[0][0], group[-1][0]
            found.append(
                Anomaly(
                    account=account,
                    service=service,
                    start=start,
                    end=end,
                    actual=sum(series[d] for d, _, _ in group),
                    expected=sum(e for _, e, _ in group),
                    score=max(s for _, _, s in group),
                    top_resource=_top_resource(charges, account, service, start, end),
                )
            )
    return sorted(found, key=lambda a: a.extra, reverse=True)


def _judge(series: Series, day: date, first: date, flagged_days: set[date]) -> tuple[float, float] | None:
    """Return (expected cost, score) for a day, or None without enough history."""
    history: list[float] = []
    past = day - timedelta(days=1)
    while past >= first and len(history) < HISTORY:
        # Skip days already flagged, or a week-long problem would become the new normal.
        if _is_weekend(past) == _is_weekend(day) and past not in flagged_days:
            history.append(series.get(past, 0.0))
        past -= timedelta(days=1)
    if len(history) < MIN_HISTORY:
        return None
    expected = statistics.median(history)
    spread = statistics.median(abs(value - expected) for value in history) * MAD_TO_SIGMA
    # A perfectly steady service has zero spread. The floor of 5% stops a rounding difference scoring infinity.
    spread = max(spread, 0.05 * expected, 1.0)
    return expected, (series.get(day, 0.0) - expected) / spread


def _is_weekend(day: date) -> bool:
    return day.weekday() >= 5


def _join_consecutive(flagged: list[tuple[date, float, float]]) -> list[list[tuple[date, float, float]]]:
    """Merge neighbouring days, so a three-day problem is one finding and not three."""
    groups: list[list[tuple[date, float, float]]] = []
    for item in flagged:
        if groups and (item[0] - groups[-1][-1][0]).days == 1:
            groups[-1].append(item)
        else:
            groups.append([item])
    return groups


def _top_resource(charges: list[Charge], account: str, service: str, start: date, end: date) -> str:
    """The resource whose cost grew most compared with its own daily average before the problem started."""
    during: dict[str, float] = defaultdict(float)
    before: dict[str, float] = defaultdict(float)
    days_before: set[date] = set()
    for c in charges:
        if c.account != account or c.service != service:
            continue
        if start <= c.day <= end:
            during[c.resource] += float(c.cost)
        elif c.day < start:
            before[c.resource] += float(c.cost)
            days_before.add(c.day)
    days = (end - start).days + 1
    return max(during, key=lambda r: during[r] - before[r] / max(len(days_before), 1) * days)
