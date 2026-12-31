"""The web service. POST an alert webhook to /v1/triage and get back runbook steps."""

from __future__ import annotations

import asyncio
import json
import logging
import secrets
import time
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from typing import Annotated, Any

from fastapi import Depends, FastAPI, Header, HTTPException, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from . import alerts, llm, runbooks
from .config import Settings
from .metrics import Metrics
from .models import Triage
from .triage import Triager

log = logging.getLogger(__name__)

MAX_BODY_BYTES = 256 * 1024
MAX_ALERTS = 20


def create_app(settings: Settings, model: llm.LLM | None = None) -> FastAPI:
    metrics = Metrics()
    books = runbooks.load(settings.runbooks_dir)  # raises on a broken runbook, so a bad deploy never goes ready
    client = llm.build(settings) if model is None else None
    triager = Triager(books, model or client, metrics)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        log.info("started", extra={"runbooks": len(books), "llm_provider": settings.llm_provider})
        yield
        if client:
            await client.aclose()

    app = FastAPI(title="Incident Copilot", version="0.1.0", lifespan=lifespan)

    @app.middleware("http")
    async def observe(request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        if request.url.path != "/v1/triage":
            return await call_next(request)
        request_id = uuid.uuid4().hex[:12]
        started = time.perf_counter()
        code = 500
        try:
            response = await call_next(request)
            code = response.status_code
            response.headers["x-request-id"] = request_id
            return response
        finally:
            elapsed = time.perf_counter() - started
            metrics.requests.labels(code=str(code)).inc()
            metrics.duration.observe(elapsed)
            if client:
                metrics.breaker_state.set(client.breaker.state)
            log.info("triage request", extra={"request_id": request_id, "code": code, "seconds": round(elapsed, 3)})

    async def require_token(authorization: Annotated[str, Header()] = "") -> None:
        if settings.allow_anonymous:
            return
        expected = f"Bearer {settings.webhook_token}"
        # compare_digest takes the same time wherever the strings differ, so timing leaks nothing.
        if not secrets.compare_digest(authorization.encode(), expected.encode()):
            raise HTTPException(status_code=401, detail="missing or wrong bearer token")

    @app.post("/v1/triage", dependencies=[Depends(require_token)])
    async def triage(request: Request) -> list[Triage]:
        payload = await _read_json(request)
        try:
            firing = alerts.parse(payload)
        except alerts.UnknownAlertFormat as error:
            raise HTTPException(status_code=422, detail=str(error)) from None
        except (KeyError, TypeError, AttributeError, ValueError):
            raise HTTPException(status_code=422, detail="the alert is missing required fields") from None
        if len(firing) > MAX_ALERTS:
            log.warning("too many alerts in one webhook", extra={"received": len(firing), "kept": MAX_ALERTS})
        # Side by side, so twenty alerts take no longer than the slowest one.
        return await asyncio.gather(*(triager.triage(alert) for alert in firing[:MAX_ALERTS]))

    @app.get("/healthz")
    async def healthz() -> dict[str, str]:
        """Is the process alive? Doesn't check the model: restarting pods won't fix someone else's outage."""
        return {"status": "ok"}

    @app.get("/readyz")
    async def readyz() -> dict[str, Any]:
        """Can it serve? Yes, once runbooks are loaded, even if the model is down."""
        return {"status": "ready", "runbooks": len(books)}

    @app.get("/metrics")
    async def prometheus_metrics() -> Response:
        return Response(generate_latest(metrics.registry), media_type=CONTENT_TYPE_LATEST)

    return app


async def _read_json(request: Request) -> dict[str, Any]:
    body = b""
    async for chunk in request.stream():
        body += chunk
        if len(body) > MAX_BODY_BYTES:
            raise HTTPException(status_code=413, detail="payload too large")
    try:
        payload = json.loads(body)
    except ValueError:
        raise HTTPException(status_code=400, detail="body is not valid JSON") from None
    if not isinstance(payload, dict):
        raise HTTPException(status_code=422, detail="expected a JSON object")
    return payload
