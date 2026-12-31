"""Read a cloud bill in FOCUS format.

FOCUS is an open standard for billing data. Azure and AWS can both export it, so one reader covers both.
"""

from __future__ import annotations

import csv
import json
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

REQUIRED_COLUMNS = {
    "BillingCurrency",
    "ChargeCategory",
    "ChargePeriodStart",
    "EffectiveCost",
    "ProviderName",
    "ResourceId",
    "ServiceName",
    "SubAccountName",
    "Tags",
}


class InvalidBill(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class Charge:
    day: date
    cost: Decimal  # Decimal, because adding thousands of floats makes totals drift from the invoice
    provider: str
    account: str
    service: str
    resource: str
    tags: dict[str, str]


def read(path: Path) -> list[Charge]:
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(parse(csv.DictReader(file)))


def parse(rows: Iterable[dict[str, str]]) -> Iterator[Charge]:
    currency = None
    for number, row in enumerate(rows, start=2):  # row 1 is the header
        if number == 2 and (missing := REQUIRED_COLUMNS - row.keys()):
            raise InvalidBill(f"not a FOCUS export, missing columns: {', '.join(sorted(missing))}")
        # Purchases (say, a one-year reservation) land on one day. EffectiveCost already spreads them over
        # the days they cover, so counting the purchase row as well would count that money twice.
        if row["ChargeCategory"] == "Purchase":
            continue
        currency = currency or row["BillingCurrency"]
        if row["BillingCurrency"] != currency:
            raise InvalidBill(
                f"line {number}: found {row['BillingCurrency']} in a {currency} bill. Export one currency."
            )
        try:
            yield Charge(
                day=date.fromisoformat(row["ChargePeriodStart"][:10]),
                cost=Decimal(row["EffectiveCost"]),
                provider=row["ProviderName"],
                account=row["SubAccountName"],
                service=row["ServiceName"],
                resource=row["ResourceId"],
                tags=_parse_tags(row["Tags"]),
            )
        except (ValueError, InvalidOperation) as error:
            raise InvalidBill(f"line {number}: {error}") from None


def _parse_tags(raw: str) -> dict[str, str]:
    """Tags are a JSON object. Names are lowercased because Azure treats "Owner" and "owner" as the same tag."""
    if not raw:
        return {}
    return {str(k).lower(): str(v).strip() for k, v in json.loads(raw).items()}
