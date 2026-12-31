import json
from pathlib import Path

import pytest

from cost_guard.cli import main

POLICY = ["--policy", str(Path(__file__).parent.parent / "policy.yaml")]


@pytest.fixture
def bill(tmp_path) -> Path:
    path = tmp_path / "bill.csv"
    assert main(["sample", str(path)]) == 0
    return path


def test_report_in_all_three_formats(bill, tmp_path, capsys):
    page, data = tmp_path / "r.html", tmp_path / "r.json"
    assert main(["report", str(bill), *POLICY, "--html", str(page), "--json", str(data)]) == 0
    assert "vm-gpu-experiment" in capsys.readouterr().out
    assert "{{" not in page.read_text()  # every placeholder was filled
    numbers = json.loads(data.read_text())
    assert sum(numbers["showback"]["costs"].values()) == pytest.approx(numbers["total"])


def test_check_sets_the_exit_code(bill, tmp_path):
    assert main(["check", str(bill), *POLICY]) == 1
    lenient = tmp_path / "policy.yaml"
    lenient.write_text("required_tags: {owner: {}}\nminimum_coverage: 0.5")
    assert main(["check", str(bill), "--policy", str(lenient)]) == 0


def test_html_from_tag_values_is_escaped(bill, tmp_path):
    hostile = bill.read_text().replace("team-shop", "<script>alert(1)</script>")
    bill.write_text(hostile)
    page = tmp_path / "r.html"
    main(["report", str(bill), *POLICY, "--html", str(page)])
    assert "<script>alert" not in page.read_text()


def test_problems_are_reported_without_a_traceback(tmp_path, capsys):
    assert main(["report", str(tmp_path / "missing.csv"), *POLICY]) == 2
    assert "Error:" in capsys.readouterr().err
