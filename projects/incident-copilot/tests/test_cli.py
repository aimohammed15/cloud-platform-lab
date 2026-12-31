from conftest import PROJECT

from incident_copilot.cli import main

RUNBOOKS = ["--runbooks", str(PROJECT / "runbooks")]


def test_triage_prints_steps_and_flags_risky_ones(capsys):
    assert main([*RUNBOOKS, "triage", str(PROJECT / "examples/alertmanager-oom.json")]) == 0
    out = capsys.readouterr().out
    assert "kubectl describe pod" in out
    assert "[changes state]" in out


def test_eval_fails_the_build_below_the_minimum(capsys):
    args = [*RUNBOOKS, "eval", "--cases", str(PROJECT / "evals/alerts.jsonl")]
    assert main([*args, "--min-hit-at-1", "0.95"]) == 0
    assert main([*args, "--min-hit-at-1", "1.01"]) == 1


def test_lint_reports_a_broken_runbook(tmp_path, capsys):
    (tmp_path / "bad.md").write_text("no front matter")
    assert main(["--runbooks", str(tmp_path), "lint"]) == 1
    assert "front matter" in capsys.readouterr().err
