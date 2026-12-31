"""A stand-in for the model API whose behaviour can be switched while it runs."""

from __future__ import annotations

import asyncio
import json
import random

from fastapi import FastAPI, Request, Response


class FakeModel:
    def __init__(self) -> None:
        self.mode = "healthy"  # healthy | hanging | errors
        self.calls = 0
        self.drill_over = asyncio.Event()
        self.app = FastAPI()
        self.app.post("/v1/chat/completions")(self.complete)

    async def complete(self, request: Request) -> Response:
        self.calls += 1
        if self.mode == "hanging":  # accept the request, then say nothing until the drill ends
            await self.drill_over.wait()
            return Response(status_code=503)
        if self.mode == "errors":
            return Response(status_code=503)

        await asyncio.sleep(random.uniform(0.4, 0.9))
        prompt = json.loads((await request.json())["messages"][1]["content"])
        best = prompt["runbooks"][0]
        answer = {
            "runbook_id": best["runbook_id"],
            "summary": f"Looks like: {best['title']}.",
            "likely_causes": ["Recent change"],
            "step_ids": [step["id"] for step in best["steps"][:3]],
        }
        body = {"choices": [{"message": {"content": json.dumps(answer)}}]}
        return Response(json.dumps(body), media_type="application/json")
