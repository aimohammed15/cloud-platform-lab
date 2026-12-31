"""Command line entry point: copilot triage | eval | lint | serve"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

from . import alerts, evals, logs, runbooks
from .config import Settings
from .metrics import Metrics
from .models import Risk, Triage
from .triage import Triager


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="copilot", description=__doc__)
    parser.add_argument("--runbooks", type=Path, default=Path("runbooks"))
    commands = parser.add_subparsers(dest="command", required=True)

    triage = commands.add_parser("triage", help="triage one alert file without a server or a model")
    triage.add_argument("file", type=Path)

    evaluate = commands.add_parser("eval", help="measure how often the right runbook is found")
    evaluate.add_argument("--cases", type=Path, default=Path("evals/alerts.jsonl"))
    evaluate.add_argument("--split", choices=["dev", "test"], default="test")
    evaluate.add_argument("--min-hit-at-1", type=float, default=0.0, help="exit 1 below this score")

    commands.add_parser("lint", help="check every runbook")

    serve = commands.add_parser("serve", help="run the web service")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8080)

    args = parser.parse_args(argv)
    if args.command == "triage":
        return _triage(args.runbooks, args.file)
    if args.command == "eval":
        return _eval(args.runbooks, args.cases, args.split, args.min_hit_at_1)
    if args.command == "lint":
        return _lint(args.runbooks)
    return _serve(args.host, args.port)


def _triage(directory: Path, file: Path) -> int:
    triager = Triager(runbooks.load(directory), llm=None, metrics=Metrics())
    for alert in alerts.parse(json.loads(file.read_text(encoding="utf-8"))):
        print(render(asyncio.run(triager.triage(alert))))
    return 0


def render(result: Triage) -> str:
    lines = [result.summary, ""]
    for number, step in enumerate(result.steps, start=1):
        lines.append(f"{number}. {step.text}")
        if step.command:
            flag = "  [changes state]" if step.risk is Risk.CHANGES_STATE else ""
            lines.append(f"     $ {step.command}{flag}")
    lines += ["", f"Escalate when: {result.escalate_when}"]
    lines += [f"Note: {warning}" for warning in result.warnings]
    return "\n".join(lines)


def _eval(directory: Path, cases_file: Path, split: str, minimum: float) -> int:
    cases = [c for c in evals.load_cases(cases_file) if c.split == split]
    covered = sum(1 for c in cases if c.expected)
    print(f"{split} split: {covered} alerts with a runbook, {len(cases) - covered} without\n")
    print(f"{'search method':<45}{'right first':>12}{'in top 3':>10}{'declined':>10}")
    results = evals.compare(runbooks.load(directory), cases)
    for name, scores in results.items():
        print(f"{name:<45}{scores.hit_at_1:>12.0%}{scores.hit_at_3:>10.0%}{scores.abstain:>10.0%}")
    shipped = list(results.values())[-1]
    if shipped.misses:
        print("\nMisses:", *shipped.misses, sep="\n  ")
    if shipped.hit_at_1 < minimum:
        print(f"\nFAILED: {shipped.hit_at_1:.0%} is below the required {minimum:.0%}")
        return 1
    return 0


def _lint(directory: Path) -> int:
    try:
        books = runbooks.load(directory)
    except runbooks.InvalidRunbook as error:
        print(f"FAILED: {error}", file=sys.stderr)
        return 1
    print(f"{len(books)} runbooks OK, {sum(len(b.steps) for b in books)} steps")
    return 0


def _serve(host: str, port: int) -> int:
    import uvicorn

    from .api import create_app

    logs.configure()
    # log_config=None keeps our JSON format. access_log is off because api.py logs each request with more detail.
    uvicorn.run(
        create_app(Settings.from_env()),
        host=host,
        port=port,
        log_config=None,
        access_log=False,
        timeout_graceful_shutdown=20,  # finish requests in progress, but exit before Kubernetes loses patience at 30 s
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
