"""Turn the findings into something people read: a terminal summary, JSON, or a single-file web page."""

from __future__ import annotations

import html
import json
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from . import anomalies, tagging
from .anomalies import Anomaly
from .focus import Charge
from .policy import Policy
from .tagging import UNALLOCATED, Coverage


@dataclass(frozen=True)
class Report:
    start: date
    end: date
    total: Decimal
    coverage: Coverage
    minimum_coverage: float
    showback_tag: str
    showback: dict[str, Decimal]
    anomalies: list[Anomaly]
    daily: list[tuple[date, float]]


def build(charges: list[Charge], policy: Policy, showback_tag: str) -> Report:
    start, end = min(c.day for c in charges), max(c.day for c in charges)
    by_day: dict[date, Decimal] = {start + timedelta(days=n): Decimal(0) for n in range((end - start).days + 1)}
    for charge in charges:
        by_day[charge.day] += charge.cost
    return Report(
        start=start,
        end=end,
        total=sum((c.cost for c in charges), Decimal(0)),
        coverage=tagging.measure(charges, policy),
        minimum_coverage=policy.minimum_coverage,
        showback_tag=showback_tag,
        showback=tagging.showback(charges, showback_tag),
        anomalies=anomalies.detect(charges),
        daily=[(day, float(cost)) for day, cost in by_day.items()],
    )


def money(value: Decimal | float) -> str:
    return f"${value:,.0f}"


def to_text(r: Report) -> str:
    lines = [
        f"Spend {r.start} to {r.end}: {money(r.total)}",
        f"Properly tagged: {r.coverage.share:.0%} of spend (minimum {r.minimum_coverage:.0%})",
        "",
        "Coverage by tag",
        *(f"  {name:<14}{share:>5.0%}" for name, share in r.coverage.by_tag.items()),
        "",
        f"Spend by {r.showback_tag}",
        *(f"  {name:<16}{money(cost):>10}{float(cost / r.total):>7.0%}" for name, cost in r.showback.items()),
        "",
        "Fix these tags first",
        *(f"  {money(o.cost):>8}  {o.resource:<20}{', '.join(o.problems)}" for o in r.coverage.offenders[:5]),
        "",
        "Unusual spend",
        *(f"  +{money(a.extra):<8}{_dates(a):<16}{a.service} in {a.account} ({a.top_resource})" for a in r.anomalies),
    ]
    if not r.anomalies:
        lines.append("  none")
    return "\n".join(lines)


def to_json(r: Report) -> str:
    return json.dumps(
        {
            "period": {"start": r.start.isoformat(), "end": r.end.isoformat()},
            "total": float(r.total),
            "tag_coverage": {"share": r.coverage.share, "minimum": r.minimum_coverage, "by_tag": r.coverage.by_tag},
            "showback": {"tag": r.showback_tag, "costs": {k: float(v) for k, v in r.showback.items()}},
            "untagged": [
                {"resource": o.resource, "service": o.service, "cost": float(o.cost), "problems": o.problems}
                for o in r.coverage.offenders
            ],
            "anomalies": [
                {
                    "account": a.account,
                    "service": a.service,
                    "resource": a.top_resource,
                    "start": a.start.isoformat(),
                    "end": a.end.isoformat(),
                    "expected": round(a.expected, 2),
                    "actual": round(a.actual, 2),
                    "extra": round(a.extra, 2),
                }
                for a in r.anomalies
            ],
        },
        indent=2,
    )


def to_html(r: Report) -> str:
    """Fill in template.html. Every value from the bill is escaped, because tag values are typed by strangers."""
    template = (Path(__file__).parent / "template.html").read_text(encoding="utf-8")
    e = html.escape
    largest = max(r.showback.values())

    values = {
        "period": f"{r.start:%b} {r.start.day} to {r.end:%b} {r.end.day}, {r.end.year}",
        "total": money(r.total),
        "coverage": f"{r.coverage.share:.0%}",
        "coverage_note": (
            f"Below the {r.minimum_coverage:.0%} minimum"
            if r.coverage.share < r.minimum_coverage
            else f"Meets the {r.minimum_coverage:.0%} minimum"
        ),
        "extra": money(sum(a.extra for a in r.anomalies)),
        "extra_note": f"Above normal, across {len(r.anomalies)} findings",
        "unallocated": money(r.showback.get(UNALLOCATED, Decimal(0))),
        "showback_tag": e(r.showback_tag),
        "daily_chart": _daily_chart(r),
        "showback_rows": "".join(
            f'<div class="bar-row"><span>{e(name)}</span><span class="track">'
            f'<span class="bar{" none" if name == UNALLOCATED else ""}" '
            f'style="width:{float(cost / largest):.1%}"></span>'
            f'</span><span class="num">{money(cost)}</span></div>'
            for name, cost in r.showback.items()
        ),
        "tag_rows": "".join(
            f'<div class="bar-row"><span>{e(name)}</span><span class="track"><span class="bar" '
            f'style="width:{share:.1%}"></span></span><span class="num">{share:.0%}</span></div>'
            for name, share in r.coverage.by_tag.items()
        ),
        "anomaly_rows": "".join(
            f"<tr><td>{_dates(a)}</td><td>{e(a.service)}<small>{e(a.account)}</small></td><td>{e(a.top_resource)}</td>"
            f'<td class="num">{money(a.expected)}</td><td class="num">{money(a.actual)}</td>'
            f'<td class="num strong">+{money(a.extra)}</td></tr>'
            for a in r.anomalies
        )
        or '<tr><td colspan="6">Nothing unusual in this period.</td></tr>',
        "offender_rows": "".join(
            f"<tr><td>{e(o.resource)}<small>{e(o.service)}</small></td><td>{e(', '.join(o.problems))}</td>"
            f'<td class="num strong">{money(o.cost)}</td></tr>'
            for o in r.coverage.offenders[:6]
        )
        or '<tr><td colspan="3">Every resource is tagged.</td></tr>',
    }
    for name, value in values.items():
        template = template.replace("{{ " + name + " }}", value)
    return template


def _dates(a: Anomaly) -> str:
    if a.start == a.end:
        return f"{a.start:%b} {a.start.day}"
    if a.start.month == a.end.month:
        return f"{a.start:%b} {a.start.day}-{a.end.day}"
    return f"{a.start:%b} {a.start.day}-{a.end:%b} {a.end.day}"


def _daily_chart(r: Report) -> str:
    """Daily spend as columns. Days with a finding are drawn in the highlight colour."""
    width, height, left, bottom, top = 920, 220, 56, 24, 8
    peak = max(cost for _, cost in r.daily)
    step = next(s for s in (50, 100, 250, 500, 1000, 2500, 5000, 10000, 25000, 50000, 100000) if peak / s <= 5)
    ceiling = max(peak, 1)
    slot = (width - left) / len(r.daily)
    bar = min(slot - 2, 24)
    flagged = {a.start + timedelta(days=n) for a in r.anomalies for n in range((a.end - a.start).days + 1)}

    def y(value: float) -> float:
        return top + (height - top - bottom) * (1 - value / ceiling)

    parts = [f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="Daily spend, with unusual days highlighted">']
    for n in range(int(peak // step) + 1):
        value = n * step
        parts.append(f'<line class="grid" x1="{left}" x2="{width}" y1="{y(value):.1f}" y2="{y(value):.1f}"/>')
        parts.append(f'<text x="{left - 8}" y="{y(value) + 4:.1f}" text-anchor="end">{money(value)}</text>')
    for n, (day, cost) in enumerate(r.daily):
        x = left + n * slot + (slot - bar) / 2
        unusual = day in flagged
        label = f"{day:%a %b} {day.day}: {money(cost)}{' (unusual)' if unusual else ''}"
        parts.append(
            f'<g class="day" data-label="{label}"><rect class="hit" x="{left + n * slot:.1f}" y="{top}" '
            f'width="{slot:.1f}" height="{height - top - bottom}"/>'
            f'<path class="{"col unusual" if unusual else "col"}" d="{_column(x, y(cost), bar, y(0))}"/></g>'
        )
        if day.day in (1, 15):
            parts.append(f'<text x="{x + bar / 2:.1f}" y="{height - 6}" text-anchor="middle">{day:%b} {day.day}</text>')
    return "".join([*parts, "</svg>"])


def _column(x: float, top: float, width: float, base: float) -> str:
    """A column with rounded top corners and a flat base."""
    radius = min(4.0, width / 2, max(base - top, 0))
    return (
        f"M{x:.1f} {base:.1f}V{top + radius:.1f}q0 {-radius:.1f} {radius:.1f} {-radius:.1f}"
        f"h{width - 2 * radius:.1f}q{radius:.1f} 0 {radius:.1f} {radius:.1f}V{base:.1f}Z"
    )
