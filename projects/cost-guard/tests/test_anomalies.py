from datetime import date, timedelta
from decimal import Decimal

from cost_guard import anomalies, evaluate
from cost_guard.focus import Charge

START = date(2026, 11, 2)  # a Monday


def bill(daily: list[float], resource: str = "vm-1") -> list[Charge]:
    return [
        Charge(START + timedelta(days=n), Decimal(str(cost)), "Microsoft", "acct", "VM", resource, {})
        for n, cost in enumerate(daily)
    ]


def test_steady_spend_is_quiet():
    assert anomalies.detect(bill([100.0] * 40)) == []


def test_a_spike_is_found_and_measured():
    costs = [100.0] * 40
    costs[30] = 300.0
    [found] = anomalies.detect(bill(costs))
    assert found.start == found.end == START + timedelta(days=30)
    assert round(found.extra) == 200


def test_quiet_weekends_do_not_make_mondays_look_unusual():
    costs = [20.0 if n % 7 in (5, 6) else 200.0 for n in range(42)]
    assert anomalies.detect(bill(costs)) == []


def test_a_long_problem_is_one_finding_and_does_not_become_the_new_normal():
    costs = [100.0] * 25 + [400.0] * 15
    [found] = anomalies.detect(bill(costs))
    assert (found.end - found.start).days == 14


def test_tiny_amounts_are_ignored_even_when_they_multiply():
    costs = [0.5] * 40
    costs[30] = 5.0
    assert anomalies.detect(bill(costs)) == []


def test_a_service_that_appears_from_nowhere_is_found():
    background = bill([100.0] * 40, "vm-old")
    new = [
        Charge(START + timedelta(days=n), Decimal(170), "Microsoft", "acct", "GPU", "vm-gpu", {}) for n in range(30, 34)
    ]
    [found] = anomalies.detect([*background, *new])
    assert found.top_resource == "vm-gpu"


def test_the_named_cause_is_the_resource_that_changed_not_the_biggest_one():
    big = bill([500.0] * 40, "vm-big")
    small = bill([50.0] * 35 + [400.0] * 5, "vm-small")
    [found] = anomalies.detect([*big, *small])
    assert found.top_resource == "vm-small"


def test_empty_bill():
    assert anomalies.detect([]) == []


def test_quality_on_generated_bills():
    """The gate. Uses 40 of the 200 reporting seeds to stay quick."""
    result = evaluate.evaluate(anomalies.detect, range(1000, 1040))
    assert result.recall >= 0.98
    assert result.precision >= 0.90
