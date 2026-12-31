from datetime import date
from decimal import Decimal

import pytest

from cost_guard import focus

ROW = {
    "ChargePeriodStart": "2026-12-01T00:00:00Z",
    "ChargeCategory": "Usage",
    "EffectiveCost": "12.50",
    "BillingCurrency": "USD",
    "ProviderName": "Microsoft",
    "SubAccountName": "shop-prod",
    "ServiceName": "Virtual Machines",
    "ResourceId": "vm-1",
    "Tags": '{"Owner": "team-shop "}',
}


def test_reads_a_charge():
    [charge] = focus.parse([ROW])
    assert charge.day == date(2026, 12, 1)
    assert charge.cost == Decimal("12.50")
    assert charge.tags == {"owner": "team-shop"}  # lowercase name, trimmed value


def test_reservation_purchases_are_not_counted_twice():
    purchase = {**ROW, "ChargeCategory": "Purchase", "BilledCost": "21900"}
    assert len(list(focus.parse([ROW, purchase]))) == 1


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"EffectiveCost": "lots"}, "line 2"),
        ({"ChargePeriodStart": "yesterday"}, "line 2"),
        ({"Tags": "{broken"}, "line 2"),
    ],
)
def test_bad_rows_say_which_line(change, message):
    with pytest.raises(focus.InvalidBill, match=message):
        list(focus.parse([{**ROW, **change}]))


def test_mixed_currencies_are_refused():
    with pytest.raises(focus.InvalidBill, match="EUR in a USD bill"):
        list(focus.parse([ROW, {**ROW, "BillingCurrency": "EUR"}]))


def test_other_file_formats_are_refused():
    with pytest.raises(focus.InvalidBill, match="not a FOCUS export"):
        list(focus.parse([{"Date": "2026-12-01", "Cost": "1"}]))
