"""Prometheus metrics. The alert rules in deploy/alerts are built on the first two."""

from __future__ import annotations

from prometheus_client import CollectorRegistry, Counter, Gauge, Histogram


class Metrics:
    """Grouped in a class with its own registry, so each test gets a clean set."""

    def __init__(self) -> None:
        self.registry = CollectorRegistry()
        self.requests = Counter(
            "copilot_requests_total", "Webhook requests by HTTP status", ["code"], registry=self.registry
        )
        self.duration = Histogram(
            "copilot_request_duration_seconds",
            "Time to answer a webhook",
            buckets=(0.01, 0.05, 0.1, 0.25, 0.5, 1, 2, 4, 6, 8, 12),
            registry=self.registry,
        )
        self.triages = Counter(
            "copilot_triages_total", "Alerts triaged, by how the answer was made", ["mode"], registry=self.registry
        )
        self.llm_calls = Counter("copilot_llm_calls_total", "Model calls by result", ["result"], registry=self.registry)
        self.guardrail_drops = Counter(
            "copilot_guardrail_drops_total", "Model output removed, by reason", ["reason"], registry=self.registry
        )
        self.breaker_state = Gauge("copilot_breaker_state", "0 closed, 1 half-open, 2 open", registry=self.registry)
