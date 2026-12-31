from datetime import date
from decimal import Decimal

import pytest

from cost_guard import policy, tagging
from cost_guard.focus import Charge
from cost_guard.policy import InvalidPolicy, Policy, TagRule

RULES = Policy(rules=(TagRule("owner"), TagRule("environment", allowed=frozenset({"dev", "prod"}))))


def charge(cost: str, resource: str = "r", day: int = 1, service: str = "VM", **tags: str) -> Charge:
    return Charge(date(2026, 12, day), Decimal(cost), "Microsoft", "acct", service, resource, tags)


def test_coverage_is_measured_in_money_not_in_resources():
    cheap = [charge("1", f"ip-{n}") for n in range(9)]
    big = charge("91", "db", owner="a", environment="prod")
    assert tagging.measure([*cheap, big], RULES).share == pytest.approx(0.91)


def test_a_misspelled_value_counts_as_a_problem():
    [offender] = tagging.measure([charge("5", owner="a", environment="production")], RULES).offenders
    assert offender.problems == ("environment invalid",)


def test_offenders_are_sorted_by_cost():
    result = tagging.measure([charge("5", "small"), charge("50", "large")], RULES)
    assert [o.resource for o in result.offenders] == ["large", "small"]


def test_exempt_services_are_left_out():
    rules = Policy(rules=RULES.rules, exempt_services=frozenset({"Support"}))
    result = tagging.measure([charge("100", service="Support"), charge("10", owner="a", environment="dev")], rules)
    assert result.share == 1.0


def test_showback_adds_up_to_the_whole_bill():
    charges = [charge("10.10", owner="a"), charge("20.20", owner="b"), charge("30.30")]
    split = tagging.showback(charges, "owner")
    assert split == {"(unallocated)": Decimal("30.30"), "b": Decimal("20.20"), "a": Decimal("10.10")}
    assert sum(split.values()) == Decimal("60.60")


def test_policy_file_is_checked(tmp_path):
    file = tmp_path / "policy.yaml"
    file.write_text("required_tags: {owner: {allowd: [a]}}")
    with pytest.raises(InvalidPolicy, match="allowd"):
        policy.load(file)
    file.write_text("minimum_coverage: 0.9")
    with pytest.raises(InvalidPolicy, match="nothing to check"):
        policy.load(file)
