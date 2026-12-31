"""How much of the spend is properly tagged, and who should pay for what."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal

from .focus import Charge
from .policy import Policy

UNALLOCATED = "(unallocated)"


@dataclass(frozen=True)
class Offender:
    resource: str
    service: str
    account: str
    cost: Decimal
    problems: tuple[str, ...]  # e.g. ("owner missing", "environment invalid")


@dataclass(frozen=True)
class Coverage:
    """Measured in money, not resource count: one untagged database matters more than fifty untagged IPs."""

    total: Decimal
    compliant: Decimal
    by_tag: dict[str, float]
    offenders: tuple[Offender, ...]

    @property
    def share(self) -> float:
        return float(self.compliant / self.total) if self.total else 1.0


def measure(charges: list[Charge], policy: Policy) -> Coverage:
    total = compliant = Decimal(0)
    tagged: dict[str, Decimal] = {rule.name: Decimal(0) for rule in policy.rules}
    costs: dict[str, Decimal] = defaultdict(Decimal)
    details: dict[str, tuple[Charge, tuple[str, ...]]] = {}

    for charge in charges:
        if charge.service in policy.exempt_services:
            continue
        total += charge.cost
        problems = []
        for rule in policy.rules:
            if problem := rule.problem(charge.tags):
                problems.append(f"{rule.name} {problem}")
            else:
                tagged[rule.name] += charge.cost
        if problems:
            costs[charge.resource] += charge.cost
            details[charge.resource] = (charge, tuple(problems))  # the latest day wins, so fixed tags stop showing
        else:
            compliant += charge.cost

    offenders = [
        Offender(resource, charge.service, charge.account, costs[resource], problems)
        for resource, (charge, problems) in details.items()
    ]
    return Coverage(
        total=total,
        compliant=compliant,
        by_tag={name: float(cost / total) if total else 1.0 for name, cost in tagged.items()},
        offenders=tuple(sorted(offenders, key=lambda o: o.cost, reverse=True)),
    )


def showback(charges: list[Charge], tag: str) -> dict[str, Decimal]:
    """Split the bill by one tag. Spend without the tag is shown, not hidden, so the total still matches."""
    totals: dict[str, Decimal] = defaultdict(Decimal)
    for charge in charges:
        totals[charge.tags.get(tag.lower()) or UNALLOCATED] += charge.cost
    return dict(sorted(totals.items(), key=lambda item: item[1], reverse=True))
