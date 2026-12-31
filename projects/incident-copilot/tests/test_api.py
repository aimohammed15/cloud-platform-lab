import dataclasses
import json

import pytest
from conftest import PROJECT
from fastapi.testclient import TestClient

from incident_copilot.api import create_app
from incident_copilot.config import ConfigError, Settings

AUTH = {"authorization": "Bearer test-token"}


@pytest.fixture
def client(settings):
    with TestClient(create_app(dataclasses.replace(settings, llm_provider="none"))) as test_client:
        yield test_client


@pytest.fixture
def payload() -> dict:
    return json.loads((PROJECT / "examples/alertmanager-oom.json").read_text())


def test_triage_end_to_end(client, payload):
    response = client.post("/v1/triage", json=payload, headers=AUTH)
    assert response.status_code == 200
    [result] = response.json()
    assert result["runbook_id"] == "pod-out-of-memory"
    assert "hunter2" not in response.text
    assert response.headers["x-request-id"]


@pytest.mark.parametrize("headers", [{}, {"authorization": "Bearer wrong"}, {"authorization": "test-token"}])
def test_requests_without_the_right_token_are_refused(client, payload, headers):
    assert client.post("/v1/triage", json=payload, headers=headers).status_code == 401


@pytest.mark.parametrize(
    ("body", "code"),
    [
        (b"not json", 400),
        (b"[]", 422),
        (b'{"hello": "world"}', 422),
        (b'{"schemaId": "azureMonitorCommonAlertSchema"}', 422),
        (b'{"alerts": "oops", "groupKey": "x"}', 422),
        (b" " * 300_000, 413),
    ],
)
def test_bad_input_gets_a_4xx_not_a_crash(client, body, code):
    assert client.post("/v1/triage", content=body, headers=AUTH).status_code == code


def test_metrics_count_requests_and_modes(client, payload):
    client.post("/v1/triage", json=payload, headers=AUTH)
    client.post("/v1/triage", json=payload)
    text = client.get("/metrics").text
    assert 'copilot_requests_total{code="200"} 1.0' in text
    assert 'copilot_requests_total{code="401"} 1.0' in text
    assert 'copilot_triages_total{mode="runbook_only"} 1.0' in text


def test_health_endpoints_need_no_token(client):
    assert client.get("/healthz").status_code == 200
    assert client.get("/readyz").json() == {"status": "ready", "runbooks": 12}


def test_refuses_to_start_without_a_token():
    with pytest.raises(ConfigError, match="COPILOT_WEBHOOK_TOKEN"):
        Settings.from_env({})


def test_settings_come_from_the_environment():
    settings = Settings.from_env(
        {
            "COPILOT_WEBHOOK_TOKEN": "t",
            "COPILOT_LLM_PROVIDER": "openai",
            "COPILOT_LLM_BASE_URL": "https://x.openai.azure.com/openai/v1/",
            "COPILOT_LLM_MODEL": "triage",
        }
    )
    assert settings.llm_base_url == "https://x.openai.azure.com/openai/v1"
    assert settings.llm_auth == "entra"
