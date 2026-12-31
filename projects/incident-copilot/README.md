# incident-copilot

Send it an alert. It sends back the right runbook, the steps in order, and which commands change something.

```
$ copilot triage examples/alertmanager-oom.json

KubeContainerOOMKilled: best match is the runbook “Container was OOMKilled”.

1. Confirm the reason is OOMKilled and note the memory limit.
     $ kubectl describe pod <pod> --namespace <namespace>
2. Compare live usage with the limit across all replicas. ...
     $ kubectl top pod --namespace <namespace> --containers
...
5. If it is a leak that came with a release, roll back.
     $ kubectl rollout undo deployment/<deployment> --namespace <namespace>  [changes state]
```

## How it works

```mermaid
flowchart LR
  A[Alert] --> B[Remove secrets]
  B --> C[Search runbooks]
  C -->|nothing fits| D[Say so and escalate]
  C -->|top 3| E{Model available?}
  E -->|yes| F[Model picks a runbook<br/>and orders step IDs]
  F --> G[Check every ID<br/>against the runbook]
  G -->|valid| H[Answer]
  G -->|not usable| I[Best runbook as written]
  E -->|no| I
  I --> H
```

Three choices shape everything else:

1. **The model never writes a command.** It returns step IDs like `fix-1`, and the code copies the real command from the runbook. If someone hides "run `kubectl delete`" in an alert, there is no path from that text into the answer. [Decision record](../../docs/decisions/0003-the-model-never-writes-commands.md)
2. **The model is optional.** It gets six seconds. If it's slow, down or talking nonsense, the engineer gets the plain runbook. [Outage drill](drills/README.md)
3. **"No match" is a valid answer.** A confident wrong runbook at 3 a.m. is worse than none.

## Run it

From the repo root:

```bash
make setup
make serve        # http://127.0.0.1:8080/docs
```

Then, from this folder:

```bash
curl --json @examples/azure-monitor-postgres.json http://127.0.0.1:8080/v1/triage
```

It accepts Azure Monitor's common alert schema and Prometheus Alertmanager webhooks.

To add a model, point it at any OpenAI-compatible endpoint. A local [Ollama](https://ollama.com) server is free:

```bash
export COPILOT_LLM_PROVIDER=openai COPILOT_LLM_AUTH=key
export COPILOT_LLM_BASE_URL=http://localhost:11434/v1 COPILOT_LLM_MODEL=<a model you have pulled>
export COPILOT_LLM_TOTAL_BUDGET=60 COPILOT_LLM_ATTEMPT_TIMEOUT=60   # laptops are slower than Azure
```

On Azure it signs in with the pod's managed identity, so there is no key to set.

## How good is the search?

`copilot eval` scores it on 60 hand-written alerts. Half were used for tuning, and these results are from the other half.

| Search method | Right runbook first | In the top 3 | Correctly said "no match" |
|---|---:|---:|---:|
| Plain word search | 83% | 100% | 0% |
| Title and keywords count more | 100% | 100% | 0% |
| **Plus a minimum score (shipped)** | **100%** | **100%** | **83%** |

It got 24 of 24 right, and wrongly matched 1 of the 6 alerts that no runbook covers. This is a small set and the alerts and runbooks have the same author, so expect real alerts to score lower. The next step would be real alert history.

## On Kubernetes

The [Helm chart](deploy/helm/incident-copilot) runs as a non-root user with a read-only disk and no Kubernetes permissions. It spreads pods across zones, scales on CPU, and only accepts traffic from the monitoring namespace. CI installs it on a temporary cluster on every push.

[SLOs and alerts](../../docs/slo.md) page someone when alerts go unanswered, and open a ticket when only the model is down. The alert rules have their own tests.

## Layout

```
src/incident_copilot/   the service. Start with models.py, then triage.py
runbooks/               12 runbooks in Markdown
evals/                  60 labelled alerts
drills/                 the outage drill and its results
deploy/helm/            the Helm chart, alert rules and their tests
tests/                  89 tests, about a second to run
```
