# Cloud Platform Lab

[![CI](https://github.com/aimohammed15/cloud-platform-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/aimohammed15/cloud-platform-lab/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Three projects that work together: a private AI platform on Azure, a service that runs on it and helps on-call engineers respond to alerts, and a tool that keeps the bill honest.

By **Ali Mohammed**, cloud infrastructure engineer. [LinkedIn](https://www.linkedin.com/in/amohamm2)

![How the three projects fit together](docs/images/architecture.svg)

| Project | What it does | Built with |
|---|---|---|
| [**azure-ai-platform**](projects/azure-ai-platform) | A private AKS and Azure OpenAI platform with no public endpoints and no stored credentials | Terraform, Terragrunt, Azure Policy |
| [**incident-copilot**](projects/incident-copilot) | Turns an alert into the right runbook and next steps, and keeps working when the AI model is down | Python, FastAPI, Kubernetes, Helm, Prometheus |
| [**cost-guard**](projects/cost-guard) | Finds untagged spend, splits the bill by team, and flags unusual costs on Azure and AWS | Python |

## Results

Every number comes from a command in this repo, so you can check it.

| What was tested | Result | Run it |
|---|---|---|
| Model outage under steady load | **100%** of alerts still answered. With the protections turned off, 23% | `make drill` |
| Finding the right runbook, on alerts not used for tuning | **24 of 24** right. Correctly declined 5 of 6 alerts that no runbook covers | `make eval` |
| Finding planted cost problems in 200 generated bills | **99.9%** caught, with 8x fewer false alarms than the usual "1.5x the average" rule | `make eval` |
| Security rules on the Azure platform | **30** Terraform tests, including "no public endpoint" and "no API keys" | `make test-terraform` |

![Response time during a model outage, with protections on and off](projects/incident-copilot/drills/results/drill.svg)

The drill turned up a surprise. Without a time limit and a circuit breaker, the service stayed broken *after* the model recovered, because calls that never finished had used up every connection. [Read the write-up](projects/incident-copilot/drills/README.md).

## Try it

You need Python 3.12 or newer. No cloud account, no API key, no cost.

```bash
git clone https://github.com/aimohammed15/cloud-platform-lab.git
cd cloud-platform-lab
make setup
make demo
```

`make demo` triages a sample alert, then writes a cost report to `cost-report.html`. Run `make help` to see everything else.

## Find your way around

- **Reviewing this for a role?** Read [triage.py](projects/incident-copilot/src/incident_copilot/triage.py), [aks/main.tf](projects/azure-ai-platform/modules/aks/main.tf) and [the outage drill](projects/incident-copilot/drills/README.md). About ten minutes.
- **Want to understand all of it?** The [code tour](docs/code-tour.md) gives a reading order.
- **Wondering why it's built this way?** Each big choice has a one-page [decision record](docs/decisions), including what was given up.

## Scope

- Everything runs on made-up data. Nothing here comes from an employer or a customer.
- The Terraform is checked against the real Azure provider with a simulated Azure behind it, so CI is free and needs no cloud credentials. Applying it for real creates billable resources.
- Every push also installs the service on a temporary Kubernetes cluster and sends it an alert.
