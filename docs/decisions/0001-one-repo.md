# 1. Three projects that connect, in one repo

**Decision.** Keep the platform, the service and the cost tool together, and make them share real details: the platform outputs the service's Helm settings, and the cost tool checks the same tags the platform enforces.

**Why.** Most real problems sit between systems. Separate demo repos hide that. In one repo, a change that breaks another project shows up in the same pull request.

**What it costs.** CI runs everything on every change. That takes a few minutes here, but a larger team would want to run only what changed.
