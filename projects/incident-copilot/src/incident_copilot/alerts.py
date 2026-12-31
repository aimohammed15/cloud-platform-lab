"""Convert each monitoring tool's webhook format into our Alert model.

Two formats are supported: Azure Monitor's common alert schema and Prometheus Alertmanager.
"""

from __future__ import annotations

from typing import Any

from .models import Alert, Severity

_AZURE_SEVERITY = {
    "Sev0": Severity.CRITICAL,
    "Sev1": Severity.ERROR,
    "Sev2": Severity.WARNING,
    "Sev3": Severity.INFO,
    "Sev4": Severity.INFO,
}


class UnknownAlertFormat(ValueError):
    pass


def parse(payload: dict[str, Any]) -> list[Alert]:
    """Detect the format and return the alerts that are currently firing."""
    if payload.get("schemaId") == "azureMonitorCommonAlertSchema":
        return _from_azure_monitor(payload)
    if "alerts" in payload and "groupKey" in payload:
        return _from_alertmanager(payload)
    raise UnknownAlertFormat("expected an Azure Monitor common alert or an Alertmanager webhook")


def _from_azure_monitor(payload: dict[str, Any]) -> list[Alert]:
    essentials = payload["data"]["essentials"]
    if essentials.get("monitorCondition") == "Resolved":
        return []
    # The last part of an Azure resource ID is the resource's name.
    targets = [str(t).rsplit("/", 1)[-1] for t in essentials.get("alertTargetIDs", [])]
    return [
        Alert(
            id=str(essentials["alertId"]).rsplit("/", 1)[-1],
            source="azure-monitor",
            title=essentials["alertRule"],
            description=essentials.get("description") or "",
            severity=_AZURE_SEVERITY.get(essentials.get("severity", ""), Severity.WARNING),
            resource=", ".join(targets),
        )
    ]


def _from_alertmanager(payload: dict[str, Any]) -> list[Alert]:
    alerts = []
    for item in payload["alerts"]:
        if item.get("status") != "firing":
            continue
        labels = {str(k): str(v) for k, v in item.get("labels", {}).items()}
        annotations = item.get("annotations", {})
        severity = labels.pop("severity", "warning").lower()
        title = labels.pop("alertname", "unnamed alert")
        summary = annotations.get("summary", "")
        description = annotations.get("description", "")
        alerts.append(
            Alert(
                id=item.get("fingerprint", ""),
                source="alertmanager",
                title=title,
                description=" ".join(part for part in (summary, description) if part),
                severity=Severity(severity) if severity in Severity else Severity.WARNING,
                resource=labels.get("pod") or labels.get("node") or labels.get("instance") or "",
                labels=labels,
            )
        )
    return alerts
