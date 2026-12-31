"""Generate a realistic made-up bill, with cost problems planted at known places.

Because we know where the problems are, we can measure whether the detector finds them (see evaluate.py).
The same seed always gives the same bill.
"""

from __future__ import annotations

import csv
import json
import random
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

DAYS = 60
START = date(2026, 11, 1)


@dataclass(frozen=True)
class Resource:
    provider: str
    account: str
    service: str
    name: str
    daily_cost: float
    tags: dict[str, str]
    weekend_factor: float = 1.0
    noise: float = 0.06


@dataclass(frozen=True)
class Planted:
    """A problem we put in the bill on purpose."""

    account: str
    service: str
    start: date
    days: int


def _tags(owner: str, environment: str, cost_center: str) -> dict[str, str]:
    return {"owner": owner, "environment": environment, "cost-center": cost_center}


SHOP, DATA, ML = ("team-shop", "cc-1001"), ("team-data", "cc-1002"), ("team-ml", "cc-1003")
AZ, AWS = "Microsoft", "AWS"

RESOURCES = [
    Resource(AZ, "shop-prod", "Azure Kubernetes Service", "aks-shop", 210, _tags(SHOP[0], "prod", SHOP[1]), 0.8),
    Resource(AZ, "shop-prod", "Azure Database for PostgreSQL", "psql-shop", 145, _tags(SHOP[0], "prod", SHOP[1])),
    Resource(AZ, "shop-prod", "Azure Cache for Redis", "redis-shop", 38, _tags(SHOP[0], "prod", SHOP[1])),
    Resource(AZ, "shop-prod", "Application Gateway", "agw-shop", 31, _tags(SHOP[0], "production", SHOP[1])),
    Resource(AZ, "shop-prod", "Azure Monitor", "log-shop", 44, {"environment": "prod"}, 0.8, 0.10),
    Resource(AZ, "shop-prod", "Storage Accounts", "stshopmedia", 27, _tags(SHOP[0], "prod", SHOP[1])),
    Resource(AZ, "shop-dev", "Azure Kubernetes Service", "aks-shop-dev", 48, _tags(SHOP[0], "dev", SHOP[1]), 0.35),
    Resource(AZ, "shop-dev", "Virtual Machines", "vm-build-agents", 36, {"owner": "team-shop"}, 0.2, 0.12),
    Resource(AZ, "shop-dev", "Azure Database for PostgreSQL", "psql-shop-dev", 14, _tags(SHOP[0], "dev", SHOP[1])),
    Resource(AZ, "analytics", "Azure Databricks", "dbw-analytics", 165, _tags(DATA[0], "prod", DATA[1]), 0.5, 0.12),
    Resource(AZ, "analytics", "Storage Accounts", "stdatalake", 72, _tags(DATA[0], "prod", DATA[1])),
    Resource(AZ, "analytics", "Virtual Machines", "vm-legacy-etl", 41, {}),
    Resource(AZ, "ml-platform", "Azure OpenAI", "oai-assistant", 88, _tags(ML[0], "prod", ML[1]), 0.6, 0.14),
    Resource(AZ, "ml-platform", "Virtual Machines", "vm-notebooks", 52, _tags(ML[0], "dev", ML[1]), 0.3, 0.12),
    Resource(AZ, "ml-platform", "Container Registry", "crml", 7, _tags(ML[0], "prod", ML[1])),
    Resource(AWS, "partner-api", "Amazon Elastic Compute Cloud", "i-0partnerapi", 64, _tags(SHOP[0], "prod", "1001")),
    Resource(
        AWS, "partner-api", "Amazon Relational Database Service", "partner-db", 58, _tags(SHOP[0], "prod", SHOP[1])
    ),
    Resource(AWS, "partner-api", "AWS Data Transfer", "partner-egress", 19, _tags(SHOP[0], "prod", SHOP[1]), 0.7, 0.15),
    Resource(AWS, "partner-api", "Amazon Simple Storage Service", "partner-exports", 11, {}),
]

# What can go wrong, as (account, service, resource, extra cost per day, days it lasts, tags).
PROBLEMS = [
    ("ml-platform", "Azure OpenAI", "oai-assistant", 240, 3, _tags(ML[0], "prod", ML[1])),  # a retry loop
    ("ml-platform", "Virtual Machines", "vm-gpu-experiment", 175, 9, {}),  # a GPU machine nobody turned off
    ("shop-prod", "Azure Monitor", "log-shop", 95, 2, {"environment": "prod"}),  # debug logging left on
    ("partner-api", "AWS Data Transfer", "partner-egress", 60, 2, _tags(SHOP[0], "prod", SHOP[1])),  # a bad export
    ("analytics", "Azure Databricks", "dbw-analytics", 190, 1, _tags(DATA[0], "prod", DATA[1])),  # a runaway job
]


def generate(seed: int) -> tuple[list[dict[str, str]], list[Planted]]:
    rng = random.Random(seed)
    rows = []

    for resource in RESOURCES:
        growth = rng.uniform(-0.002, 0.004)  # real services drift up or down a little every day
        for offset in range(DAYS):
            day = START + timedelta(days=offset)
            cost = resource.daily_cost * (1 + growth * offset) * max(0.1, rng.gauss(1, resource.noise))
            if day.weekday() >= 5:
                cost *= resource.weekend_factor
            rows.append(
                _row(resource.provider, resource.account, resource.service, resource.name, day, cost, resource.tags)
            )

    planted = []
    for account, service, name, extra, days, tags in PROBLEMS:
        start = START + timedelta(days=rng.randint(30, DAYS - days))
        provider = AWS if account == "partner-api" else AZ
        for offset in range(days):
            cost = extra * rng.uniform(0.85, 1.15)
            rows.append(_row(provider, account, service, name, start + timedelta(days=offset), cost, tags))
        planted.append(Planted(account, service, start, days))

    # A one-year reservation: a big invoice line that is not a problem and must not be flagged.
    purchase = _row(AZ, "shop-prod", "Virtual Machines", "reservation-1y", START + timedelta(days=40), 0, {})
    rows.append({**purchase, "ChargeCategory": "Purchase", "BilledCost": "21900.00"})
    return rows, planted


def write(path: Path, seed: int = 7) -> list[Planted]:
    rows, planted = generate(seed)
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return planted


def _row(
    provider: str, account: str, service: str, name: str, day: date, cost: float, tags: dict[str, str]
) -> dict[str, str]:
    return {
        "ChargePeriodStart": f"{day.isoformat()}T00:00:00Z",
        "ChargeCategory": "Usage",
        "BilledCost": f"{cost:.4f}",
        "EffectiveCost": f"{cost:.4f}",
        "BillingCurrency": "USD",
        "ProviderName": provider,
        "SubAccountName": account,
        "ServiceName": service,
        "ResourceId": name,
        "Tags": json.dumps(tags) if tags else "",
    }
