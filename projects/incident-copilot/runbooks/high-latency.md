---
id: high-latency
title: Request latency is high
keywords: [latency, slow, p95, p99, duration, response, throttled, throttling, cpu, HighLatency, timeout]
---

## Symptoms

p95 or p99 response time is above the objective while the error rate is still normal. Users say the site is slow.

## Diagnose

1. Compare p50 with p99. If only p99 moved, a subset is slow: one replica, one tenant or one query. If p50 moved too, everything is slow.
2. Check whether pods are at their CPU limit. A throttled container is slow without looking busy at node level.
   ```bash
   kubectl top pod --namespace <namespace> --containers
   ```
3. Check whether the autoscaler has already hit its maximum.
   ```bash
   kubectl get hpa --namespace <namespace>
   ```

## Fix

1. The autoscaler is at its maximum: raise the ceiling.
   ```bash
   kubectl patch hpa <hpa> --namespace <namespace> --patch '{"spec":{"maxReplicas":<count>}}'
   ```
2. One replica is the outlier: delete it and let the deployment replace it.
   ```bash
   kubectl delete pod <pod> --namespace <namespace>
   ```

## Escalate

Latency tracks a downstream dependency rather than your own pods. Page the team that owns the dependency and share the time the two graphs diverged.
