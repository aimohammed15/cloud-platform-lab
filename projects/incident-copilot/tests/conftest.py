from __future__ import annotations

from pathlib import Path

import pytest

from incident_copilot import runbooks
from incident_copilot.config import Settings
from incident_copilot.models import Alert
from incident_copilot.runbooks import Runbook

PROJECT = Path(__file__).parent.parent


@pytest.fixture(scope="session")
def books() -> list[Runbook]:
    return runbooks.load(PROJECT / "runbooks")


@pytest.fixture
def settings() -> Settings:
    return Settings(
        runbooks_dir=PROJECT / "runbooks",
        webhook_token="test-token",
        llm_provider="openai",
        llm_base_url="http://model.test/openai/v1",
        llm_model="triage",
        llm_auth="key",
        llm_api_key="unused",
        llm_attempt_timeout=0.2,
        llm_total_budget=2.0,
        breaker_threshold=3,
    )


@pytest.fixture
def oom_alert() -> Alert:
    return Alert(
        id="1",
        source="test",
        title="KubeContainerOOMKilled",
        description="Container search was OOMKilled",
        resource="s-0",
    )
