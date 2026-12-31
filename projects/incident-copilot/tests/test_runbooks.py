import pytest

from incident_copilot import runbooks
from incident_copilot.models import Risk
from incident_copilot.runbooks import InvalidRunbook, classify, parse

VALID = """---
id: example
title: Example
keywords: [example]
---

## Symptoms
Something is wrong.

## Diagnose
1. Look at the pods.
   ```bash
   kubectl get pods --namespace <namespace>
   ```

## Fix
1. Restart it.
   ```bash
   kubectl rollout restart deployment/<name>
   ```

## Escalate
It is still wrong.
"""


def test_every_shipped_runbook_loads(books):
    assert len(books) == 12


def test_steps_are_numbered_and_classified():
    book = parse(VALID, "example")
    assert [(s.id, s.risk) for s in book.steps] == [("diagnose-1", Risk.READ_ONLY), ("fix-1", Risk.CHANGES_STATE)]


@pytest.mark.parametrize(
    ("change", "problem"),
    [
        (("## Escalate", "## Other"), "missing or empty sections: Escalate"),
        (("id: example", "id: different"), "must match the file name"),
        (("kubectl get pods", "kubectl delete pods"), "belongs under Fix"),
        (("1. Restart it.", "Restart it."), "at least one numbered step"),
    ],
)
def test_bad_runbooks_are_rejected(change, problem):
    with pytest.raises(InvalidRunbook, match=problem):
        parse(VALID.replace(*change), "example")


@pytest.mark.parametrize(
    "command",
    [
        "kubectl get pods",
        "kubectl describe node <node>",
        "kubectl rollout history deployment/x",
        "az aks show --name x",
        "az network private-dns link vnet list --zone-name <zone>",
        "openssl s_client -connect <host>:443 </dev/null",
    ],
)
def test_read_only_commands(command: str):
    assert classify(command) is Risk.READ_ONLY


@pytest.mark.parametrize(
    "command",
    [
        "kubectl delete pod x",
        "kubectl rollout undo deployment/x",
        "az aks nodepool delete-machines --name x",
        "kubectl get pods; kubectl delete pod x",  # chained
        "kubectl get pods -o name | xargs kubectl delete",  # piped
        "kubectl get secret x -o yaml > /tmp/x",  # redirected
        "kubectl get pods $(kubectl delete pod x)",  # substituted
        "some-tool-we-have-never-heard-of",
    ],
)
def test_anything_else_counts_as_changing_state(command: str):
    assert classify(command) is Risk.CHANGES_STATE


def test_empty_directory_is_an_error(tmp_path):
    with pytest.raises(InvalidRunbook, match="no runbooks"):
        runbooks.load(tmp_path)
