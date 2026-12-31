"""Settings, read from environment variables once at startup."""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path


class ConfigError(ValueError):
    pass


@dataclass(frozen=True)
class Settings:
    runbooks_dir: Path = Path("runbooks")

    # Callers must send this as a bearer token. Empty means "refuse to start" unless allow_anonymous is set.
    webhook_token: str = ""
    allow_anonymous: bool = False

    # "none" runs on runbook search alone. "openai" calls any OpenAI-compatible endpoint, Azure included.
    llm_provider: str = "none"
    llm_base_url: str = ""
    llm_model: str = ""
    llm_auth: str = "entra"  # "entra" uses the pod's managed identity, "key" uses llm_api_key
    llm_api_key: str = ""

    # An engineer is waiting, so the whole model step gets a fixed budget. After that they get the runbook.
    llm_attempt_timeout: float = 4.0
    llm_total_budget: float = 6.0
    llm_max_attempts: int = 2
    breaker_threshold: int = 5
    breaker_cooldown: float = 15.0

    @classmethod
    def from_env(cls, env: Mapping[str, str] = os.environ) -> Settings:
        def get(name: str, default: str = "") -> str:
            return env.get(f"COPILOT_{name}", default).strip()

        settings = cls(
            runbooks_dir=Path(get("RUNBOOKS_DIR", "runbooks")),
            webhook_token=get("WEBHOOK_TOKEN"),
            allow_anonymous=get("ALLOW_ANONYMOUS").lower() == "true",
            llm_provider=get("LLM_PROVIDER", "none"),
            llm_base_url=get("LLM_BASE_URL").rstrip("/"),
            llm_model=get("LLM_MODEL"),
            llm_auth=get("LLM_AUTH", "entra"),
            llm_api_key=get("LLM_API_KEY"),
            llm_attempt_timeout=float(get("LLM_ATTEMPT_TIMEOUT", "4")),
            llm_total_budget=float(get("LLM_TOTAL_BUDGET", "6")),
            llm_max_attempts=int(get("LLM_MAX_ATTEMPTS", "2")),
            breaker_threshold=int(get("BREAKER_THRESHOLD", "5")),
            breaker_cooldown=float(get("BREAKER_COOLDOWN", "15")),
        )
        settings.validate()
        return settings

    def validate(self) -> None:
        if not self.webhook_token and not self.allow_anonymous:
            raise ConfigError("set COPILOT_WEBHOOK_TOKEN, or COPILOT_ALLOW_ANONYMOUS=true for local use")
        if self.llm_provider not in ("none", "openai"):
            raise ConfigError(f"unknown COPILOT_LLM_PROVIDER: {self.llm_provider!r}")
        if self.llm_provider == "openai":
            if not self.llm_base_url or not self.llm_model:
                raise ConfigError("COPILOT_LLM_BASE_URL and COPILOT_LLM_MODEL are required with the openai provider")
            if self.llm_auth not in ("entra", "key"):
                raise ConfigError(f"unknown COPILOT_LLM_AUTH: {self.llm_auth!r}")
