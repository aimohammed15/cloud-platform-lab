"""Command line entry point: cost-guard sample | report | check | evaluate"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import anomalies, evaluate, focus, policy, report, sample, tagging


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="cost-guard", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    make_sample = commands.add_parser("sample", help="write a made-up bill to try the tool on")
    make_sample.add_argument("file", type=Path)
    make_sample.add_argument("--seed", type=int, default=7)

    for name, help_text in (("report", "summarise a bill"), ("check", "exit 1 if too little spend is tagged")):
        command = commands.add_parser(name, help=help_text)
        command.add_argument("file", type=Path, help="a FOCUS export (CSV)")
        command.add_argument("--policy", type=Path, default=Path("policy.yaml"))
        if name == "report":
            command.add_argument("--by", default="owner", help="tag to split the bill by")
            command.add_argument("--html", type=Path, help="also write a web page")
            command.add_argument("--json", type=Path, help="also write JSON")

    commands.add_parser("evaluate", help="measure how well the anomaly detector works")

    args = parser.parse_args(argv)
    try:
        if args.command == "sample":
            sample.write(args.file, args.seed)
            print(f"Wrote {args.file}")
            return 0
        if args.command == "evaluate":
            return _evaluate()
        charges = focus.read(args.file)
        if not charges:
            raise focus.InvalidBill("the bill has no usage charges")
        rules = policy.load(args.policy)
    except (focus.InvalidBill, policy.InvalidPolicy, FileNotFoundError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2

    if args.command == "check":
        return _check(charges, rules)

    result = report.build(charges, rules, args.by)
    print(report.to_text(result))
    if args.html:
        args.html.write_text(report.to_html(result), encoding="utf-8")
    if args.json:
        args.json.write_text(report.to_json(result) + "\n", encoding="utf-8")
    return 0


def _check(charges: list[focus.Charge], rules: policy.Policy) -> int:
    coverage = tagging.measure(charges, rules)
    passed = coverage.share >= rules.minimum_coverage
    print(
        f"{'PASS' if passed else 'FAIL'}: {coverage.share:.1%} of spend is tagged, minimum {rules.minimum_coverage:.1%}"
    )
    return 0 if passed else 1


def _evaluate() -> int:
    print(f"{'detector':<26}{'problems caught':>17}{'alerts that were real':>24}{'false alarms per bill':>24}")
    for name, detector in (("1.5x the weekly average", evaluate.simple_rule), ("cost-guard", anomalies.detect)):
        r = evaluate.evaluate(detector, evaluate.REPORT_SEEDS)
        print(f"{name:<26}{r.recall:>17.1%}{r.precision:>24.1%}{r.false_alarms / r.bills:>24.2f}")
    print(f"\n{r.bills} made-up bills, {r.planted} planted problems.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
