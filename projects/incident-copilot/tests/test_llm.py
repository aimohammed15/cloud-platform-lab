import asyncio
import dataclasses
import json

import httpx2
import pytest

from incident_copilot.llm import LLMUnavailable, OpenAICompatibleLLM
from incident_copilot.resilience import State

GOOD = {"runbook_id": "pod-out-of-memory", "summary": "s", "likely_causes": ["c"], "step_ids": ["fix-1"]}


def reply(content: object) -> httpx2.Response:
    text = content if isinstance(content, str) else json.dumps(content)
    return httpx2.Response(200, json={"choices": [{"message": {"content": text}}]})


def make_llm(settings, handler, key="token"):
    async def token() -> str:
        return key

    client = httpx2.AsyncClient(transport=httpx2.MockTransport(handler))
    return OpenAICompatibleLLM(settings, token, client)


async def test_sends_the_alert_and_returns_a_suggestion(settings, books, oom_alert):
    seen = []

    def handler(request):
        seen.append(request)
        return reply(GOOD)

    suggestion = await make_llm(settings, handler).suggest(oom_alert, books[:2])
    assert suggestion.step_ids == ["fix-1"]
    assert str(seen[0].url) == "http://model.test/openai/v1/chat/completions"
    assert seen[0].headers["authorization"] == "Bearer token"
    assert json.loads(seen[0].content)["model"] == "triage"


async def test_works_without_a_key_for_local_models(settings, books, oom_alert):
    """Found by the failure drill: an empty key used to produce an invalid header, so every call failed."""

    def handler(request):
        assert "authorization" not in request.headers
        return reply(GOOD)

    assert await make_llm(settings, handler, key="").suggest(oom_alert, books[:1])


async def test_retries_a_throttled_call(settings, books, oom_alert):
    responses = iter([httpx2.Response(429), reply(GOOD)])
    suggestion = await make_llm(settings, lambda _: next(responses)).suggest(oom_alert, books[:1])
    assert suggestion.runbook_id == "pod-out-of-memory"


async def test_does_not_wait_longer_than_the_budget_for_retry_after(settings, books, oom_alert):
    calls = []

    def handler(_):
        calls.append(1)
        return httpx2.Response(429, headers={"retry-after": "60"})

    with pytest.raises(LLMUnavailable, match="http_429"):
        await asyncio.wait_for(make_llm(settings, handler).suggest(oom_alert, books[:1]), timeout=1)
    assert len(calls) == 1


async def test_does_not_retry_a_call_that_can_never_work(settings, books, oom_alert):
    calls = []

    def handler(_):
        calls.append(1)
        return httpx2.Response(401)

    with pytest.raises(LLMUnavailable, match="http_401"):
        await make_llm(settings, handler).suggest(oom_alert, books[:1])
    assert len(calls) == 1


@pytest.mark.parametrize(
    "content",
    ["not json", {"runbook_id": "x"}, {**GOOD, "command": "kubectl delete ns prod"}, {**GOOD, "step_ids": "fix-1"}],
)
async def test_answers_in_the_wrong_shape_are_rejected(settings, books, oom_alert, content):
    with pytest.raises(LLMUnavailable, match="bad_response"):
        await make_llm(settings, lambda _: reply(content)).suggest(oom_alert, books[:1])


async def test_total_budget_is_enforced_when_the_model_hangs(settings, books, oom_alert):
    async def handler(_):
        await asyncio.sleep(30)

    settings = dataclasses.replace(settings, llm_total_budget=0.1)
    with pytest.raises(LLMUnavailable, match="timeout"):
        await asyncio.wait_for(make_llm(settings, handler).suggest(oom_alert, books[:1]), timeout=1)


async def test_breaker_stops_calls_after_repeated_failures(settings, books, oom_alert):
    calls = []

    def handler(_):
        calls.append(1)
        return httpx2.Response(401)

    llm = make_llm(settings, handler)
    for _ in range(10):
        with pytest.raises(LLMUnavailable):
            await llm.suggest(oom_alert, books[:1])
    assert llm.breaker.state is State.OPEN
    assert len(calls) == 3  # the threshold in the test settings


async def test_a_cancelled_trial_call_does_not_jam_the_breaker(settings, books, oom_alert):
    """If the caller hangs up during the one trial call, the breaker must reopen, not wait forever for a result."""

    async def handler(_):
        await asyncio.sleep(30)

    llm = make_llm(dataclasses.replace(settings, breaker_threshold=1, breaker_cooldown=0), handler)
    llm.breaker.record_failure()  # open, and the zero cooldown makes the next call the trial

    trial = asyncio.create_task(llm.suggest(oom_alert, books[:1]))
    await asyncio.sleep(0.01)
    assert llm.breaker.state is State.HALF_OPEN

    trial.cancel()
    with pytest.raises(asyncio.CancelledError):
        await trial
    assert llm.breaker.state is State.OPEN
