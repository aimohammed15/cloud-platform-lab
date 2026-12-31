import pytest

from incident_copilot.redact import redact


@pytest.mark.parametrize(
    ("text", "secret"),
    [
        ("connecting with password=hunter2", "hunter2"),
        ('{"api_key": "sk-abc123def456"}', "sk-abc123def456"),
        ("AccountName=x;AccountKey=abc123==;EndpointSuffix=y", "abc123=="),
        ("postgres://admin:s3cr3t@db.internal:5432/orders", "s3cr3t"),
        ("Authorization: Bearer abcdef1234567890", "abcdef1234567890"),
        ("token eyJhbGciOi.eyJzdWIiOiIx.c2lnbmF0dXJl rejected", "eyJzdWIiOiIx"),
        ("https://x.blob.core.windows.net/c?sv=2024&sig=aBc%2F123", "aBc%2F123"),
        ("payment failed for jane.doe@example.com", "jane.doe"),
        ("card 4111 1111 1111 1111 declined", "4111 1111 1111 1111"),
    ],
)
def test_secrets_are_removed(text: str, secret: str):
    assert secret not in redact(text)


@pytest.mark.parametrize(
    "text",
    [
        "Container search was OOMKilled with exit code 137",
        "aks-user-31415926-vmss000003 has been unready for more than 15 minutes",
        "lookup redis.shop.svc.cluster.local: no such host",
        "token rate limit exceeded",
    ],
)
def test_ordinary_alert_text_is_untouched(text: str):
    assert redact(text) == text
