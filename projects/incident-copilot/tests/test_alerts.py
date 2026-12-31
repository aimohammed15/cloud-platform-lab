import json

import pytest
from conftest import PROJECT

from incident_copilot import alerts
from incident_copilot.models import Severity


def example(name: str) -> dict:
    return json.loads((PROJECT / "examples" / name).read_text())


def test_alertmanager_webhook():
    [alert] = alerts.parse(example("alertmanager-oom.json"))
    assert alert.title == "KubeContainerOOMKilled"
    assert alert.severity is Severity.CRITICAL
    assert alert.resource == "search-6d5f9c7b8-x2x7q"
    assert alert.labels["namespace"] == "shop"


def test_azure_monitor_webhook():
    [alert] = alerts.parse(example("azure-monitor-postgres.json"))
    assert alert.title == "PostgreSQL active connections"
    assert alert.severity is Severity.ERROR
    assert alert.resource == "psql-shop"


def test_resolved_alerts_are_ignored():
    alertmanager = example("alertmanager-oom.json")
    alertmanager["alerts"][0]["status"] = "resolved"
    azure = example("azure-monitor-postgres.json")
    azure["data"]["essentials"]["monitorCondition"] = "Resolved"
    assert alerts.parse(alertmanager) == []
    assert alerts.parse(azure) == []


def test_unusual_severity_becomes_a_warning_instead_of_an_error():
    payload = example("alertmanager-oom.json")
    payload["alerts"][0]["labels"]["severity"] = "page-everyone"
    assert alerts.parse(payload)[0].severity is Severity.WARNING


def test_unknown_format_is_rejected():
    with pytest.raises(alerts.UnknownAlertFormat):
        alerts.parse({"hello": "world"})
