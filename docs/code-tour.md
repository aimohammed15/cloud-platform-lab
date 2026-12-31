# Code tour

A reading order for the whole repo. Each stop builds on the one before. Files are short, and comments explain *why*, not *what*.

Set up once with `make setup`, then `make demo`.

## Part 1: The Python service (about an hour)

All in [projects/incident-copilot](../projects/incident-copilot).

| Stop | Read | Look for |
|---|---|---|
| 1 | [runbooks/pod-out-of-memory.md](../projects/incident-copilot/runbooks/pod-out-of-memory.md) | The input everything else depends on. It's written for people first |
| 2 | [models.py](../projects/incident-copilot/src/incident_copilot/models.py) | The shape of the data: an alert comes in, a triage goes out |
| 3 | [alerts.py](../projects/incident-copilot/src/incident_copilot/alerts.py) | Two different webhook formats become one shape, at the edge |
| 4 | [runbooks.py](../projects/incident-copilot/src/incident_copilot/runbooks.py) | Commands count as risky unless proven otherwise |
| 5 | [retrieval.py](../projects/incident-copilot/src/incident_copilot/retrieval.py) | A small search engine: an index, a scoring formula and a heap |
| 6 | [triage.py](../projects/incident-copilot/src/incident_copilot/triage.py) | **The heart of it.** Follow one alert from top to bottom |
| 7 | [test_triage.py](../projects/incident-copilot/tests/test_triage.py) | Fake models that misbehave, and what stops them |
| 8 | [llm.py](../projects/incident-copilot/src/incident_copilot/llm.py) and [resilience.py](../projects/incident-copilot/src/incident_copilot/resilience.py) | Timeouts, retries and the circuit breaker |
| 9 | [api.py](../projects/incident-copilot/src/incident_copilot/api.py) | How all of it becomes a web service |

## Part 2: Running it on Kubernetes (about 45 minutes)

| Stop | Read | Look for |
|---|---|---|
| 10 | [Dockerfile](../projects/incident-copilot/Dockerfile) | Two stages: one builds, one runs |
| 11 | [deployment.yaml](../projects/incident-copilot/deploy/helm/incident-copilot/templates/deployment.yaml) | Health checks, security settings, spreading across zones |
| 12 | [availability.yaml](../projects/incident-copilot/deploy/helm/incident-copilot/templates/availability.yaml) and [networkpolicy.yaml](../projects/incident-copilot/deploy/helm/incident-copilot/templates/networkpolicy.yaml) | Scaling, surviving node upgrades, and who can talk to whom |
| 13 | [slo.md](slo.md), then [rules.yaml](../projects/incident-copilot/deploy/helm/incident-copilot/alerts/rules.yaml) | When to wake someone, and when not to |
| 14 | [The outage drill](../projects/incident-copilot/drills/README.md) | Why slow is worse than down |

## Part 3: The Azure platform (about an hour)

All in [projects/azure-ai-platform](../projects/azure-ai-platform).

| Stop | Read | Look for |
|---|---|---|
| 15 | [stacks/ai-platform/main.tf](../projects/azure-ai-platform/stacks/ai-platform/main.tf) | The map: which modules exist and what they pass to each other |
| 16 | [modules/network/main.tf](../projects/azure-ai-platform/modules/network/main.tf) | Subnets, private endpoints, one way out |
| 17 | [modules/workload-identity/main.tf](../projects/azure-ai-platform/modules/workload-identity/main.tf) | About 25 lines that replace a stored password |
| 18 | [modules/aks/main.tf](../projects/azure-ai-platform/modules/aks/main.tf) | The biggest module. Read the comments first |
| 19 | [stack.tftest.hcl](../projects/azure-ai-platform/stacks/ai-platform/tests/stack.tftest.hcl) | Tests that read like a list of rules |

## Part 4: The cost tool (about 30 minutes)

All in [projects/cost-guard](../projects/cost-guard).

| Stop | Read | Look for |
|---|---|---|
| 20 | [focus.py](../projects/cost-guard/src/cost_guard/focus.py) | Checking input strictly, and why money isn't a float |
| 21 | [tagging.py](../projects/cost-guard/src/cost_guard/tagging.py) | Measuring by money, not by count |
| 22 | [anomalies.py](../projects/cost-guard/src/cost_guard/anomalies.py) | Statistics that one bad day can't fool |
| 23 | [evaluate.py](../projects/cost-guard/src/cost_guard/evaluate.py) | Proving it works by planting known problems |

## Then

Read [.github/workflows/ci.yml](../.github/workflows/ci.yml) to see how all of it gets checked on every push.
