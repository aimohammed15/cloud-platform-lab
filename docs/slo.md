# Service level objectives: incident-copilot

An SLO is a promise about how well a service works, with a number attached.

| Promise | Target over 30 days | Room for failure |
|---|---|---|
| Alerts get an answer | 99.5% | About 3.6 hours of total outage |
| Answers arrive within 4 seconds | 95% | 1 in 20 can be slower |

The room for failure is called the **error budget**. While there's budget left, ship changes. When it's gone, fix reliability first.

## Why not 99.99%?

People can still open the runbook folder themselves. An extra nine would cost far more than it's worth, and the target should reflect that.

## When does someone get woken up?

Alerts look at how fast the budget is being used up, called the **burn rate**. At 1x, the budget lasts exactly 30 days.

| Alert | Condition | Response |
|---|---|---|
| `CopilotAvailabilityFastBurn` | 14.4x for the last hour *and* the last 5 minutes. The whole budget would be gone in about two days | Page someone |
| `CopilotAvailabilitySlowBurn` | 6x for the last 6 hours *and* the last 30 minutes | Warning |
| `CopilotSlow` | Slow answers at 6x for the last hour *and* the last 5 minutes | Warning |
| `CopilotModelUnavailable` | More than half of model calls failing for 15 minutes | Ticket. Engineers still get runbooks |

Each one checks two windows. The long window ignores brief blips. The short window makes the alert stop soon after the problem is fixed.

Requests rejected for a bad token or bad data don't count against the budget. They're the caller's mistake, and counting them would let anyone page us.

The rules are in [rules.yaml](../projects/incident-copilot/deploy/helm/incident-copilot/alerts/rules.yaml), and [rules_test.yaml](../projects/incident-copilot/deploy/helm/incident-copilot/alerts/rules_test.yaml) tests them, including "a two-minute blip pages nobody".
