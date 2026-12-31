"""Failure drill: what does the on-call engineer experience when the model goes down?

Starts the real service, sends it a steady stream of alerts, and breaks the model halfway through. Runs
twice, with the protections on and then off, and writes the measurements to drills/results/.

    python drills/failure_drill.py
"""

from __future__ import annotations

import asyncio
import json
import os
import socket
import statistics
import subprocess
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import httpx2
import uvicorn

from chart import draw
from fake_model import FakeModel

PROJECT = Path(__file__).parent.parent
RESULTS = Path(__file__).parent / "results"

RATE = 10  # alerts per second
CLIENT_GIVES_UP_AFTER = 10.0  # seconds
PHASES = [("healthy", 15), ("hanging", 20), ("errors", 10), ("healthy", 20)]  # (model behaviour, seconds)

# "Off" isn't a straw man: long timeouts and no breaker are what you get by calling an API with library defaults.
PROTECTED = {"COPILOT_LLM_ATTEMPT_TIMEOUT": "2", "COPILOT_LLM_TOTAL_BUDGET": "3", "COPILOT_BREAKER_COOLDOWN": "5"}
UNPROTECTED = {
    "COPILOT_LLM_ATTEMPT_TIMEOUT": "60",
    "COPILOT_LLM_TOTAL_BUDGET": "120",
    "COPILOT_LLM_MAX_ATTEMPTS": "1",
    "COPILOT_BREAKER_THRESHOLD": "1000000",
}


@dataclass
class Sample:
    at: float  # seconds since the drill started
    phase: int
    seconds: float
    answered: bool
    mode: str


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


async def run(protections: dict[str, str]) -> tuple[list[Sample], int]:
    model, model_port, service_port = FakeModel(), free_port(), free_port()
    server = uvicorn.Server(
        uvicorn.Config(model.app, port=model_port, log_level="critical", timeout_graceful_shutdown=2)
    )
    server_task = asyncio.create_task(server.serve())

    service = subprocess.Popen(  # noqa: ASYNC220 (starting a process is quick, and nothing else is running yet)
        [sys.executable, "-m", "incident_copilot.cli", "serve", "--port", str(service_port)],
        cwd=PROJECT,
        stdout=subprocess.DEVNULL,
        env={
            **os.environ,
            "COPILOT_ALLOW_ANONYMOUS": "true",
            "COPILOT_LLM_PROVIDER": "openai",
            "COPILOT_LLM_BASE_URL": f"http://127.0.0.1:{model_port}/v1",
            "COPILOT_LLM_MODEL": "fake",
            "COPILOT_LLM_AUTH": "key",
            **protections,
        },
    )
    alert = json.loads((PROJECT / "examples/alertmanager-oom.json").read_text())
    samples: list[Sample] = []

    try:
        limits = httpx2.Limits(max_connections=None)
        async with httpx2.AsyncClient(base_url=f"http://127.0.0.1:{service_port}", limits=limits) as client:
            await wait_until_ready(client)
            started = time.perf_counter()

            async def send(phase: int) -> None:
                sent = time.perf_counter()
                try:
                    response = await client.post("/v1/triage", json=alert, timeout=CLIENT_GIVES_UP_AFTER)
                    answered, mode = response.status_code == 200, response.json()[0]["mode"]
                except httpx2.TimeoutException:
                    answered, mode = False, "gave_up"
                samples.append(Sample(sent - started, phase, time.perf_counter() - sent, answered, mode))

            async with asyncio.TaskGroup() as tasks:
                due = started
                for phase, (behaviour, duration) in enumerate(PHASES):
                    model.mode = behaviour
                    for _ in range(duration * RATE):
                        # Send on schedule even if earlier requests are stuck. Real alerts don't wait their turn.
                        tasks.create_task(send(phase))
                        due += 1 / RATE
                        await asyncio.sleep(max(0, due - time.perf_counter()))
    finally:
        service.kill()
        service.wait()
        model.drill_over.set()
        server.should_exit = True
        await server_task
    return sorted(samples, key=lambda s: s.at), model.calls


async def wait_until_ready(client: httpx2.AsyncClient) -> None:
    for _ in range(100):
        try:
            if (await client.get("/readyz")).status_code == 200:
                return
        except httpx2.TransportError:
            pass
        await asyncio.sleep(0.1)
    raise RuntimeError("the service did not start")


def percentile(values: list[float], p: float) -> float:
    return statistics.quantiles(values, n=100)[int(p) - 1]


def summarise(samples: list[Sample]) -> list[dict[str, Any]]:
    rows = []
    for phase, (behaviour, duration) in enumerate(PHASES):
        group = [s for s in samples if s.phase == phase]
        rows.append(
            {
                "phase": behaviour,
                "duration": duration,
                "alerts": len(group),
                "answered": sum(s.answered for s in group) / len(group),
                "with_ai": sum(s.mode == "assisted" for s in group) / len(group),
                "p50": percentile([s.seconds for s in group], 50),
                "p95": percentile([s.seconds for s in group], 95),
            }
        )
    return rows


def table(rows: list[dict[str, Any]]) -> str:
    lines = [
        "| Model is | Alerts | Answered within 10 s | Answered with AI | p50 | p95 |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for r in rows:
        lines.append(
            f"| {r['phase']} ({r['duration']} s) | {r['alerts']} | {r['answered']:.1%} | {r['with_ai']:.1%} "
            f"| {r['p50']:.2f} s | {r['p95']:.2f} s |"
        )
    return "\n".join(lines)


def main() -> None:
    RESULTS.mkdir(exist_ok=True)
    output = {}
    for name, protections in (("protected", PROTECTED), ("unprotected", UNPROTECTED)):
        print(f"Running with protections {'on' if name == 'protected' else 'off'}...")
        samples, model_calls = asyncio.run(run(protections))
        rows = summarise(samples)
        if rows[0]["with_ai"] < 0.95:  # a drill that never reached the model proves nothing
            sys.exit("The model wasn't used while healthy, so these results mean nothing. Check the setup.")
        answered = sum(s.answered for s in samples) / len(samples)
        output[name] = {
            "answered": answered,
            "model_calls": model_calls,
            "phases": rows,
            "samples": [asdict(s) for s in samples],
        }
        print(table(rows), f"\n\nAnswered overall: {answered:.1%}. Calls made to the model: {model_calls}.\n")

    (RESULTS / "drill.json").write_text(
        json.dumps({k: {**v, "samples": len(v["samples"])} for k, v in output.items()}, indent=2) + "\n"
    )
    series = {k: [(s["at"], s["seconds"]) for s in v["samples"]] for k, v in output.items()}
    (RESULTS / "drill.svg").write_text(draw(series, PHASES, CLIENT_GIVES_UP_AFTER))
    print(f"Wrote {RESULTS / 'drill.json'} and drill.svg")


if __name__ == "__main__":
    main()
