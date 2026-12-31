---
id: http-5xx-spike
title: HTTP 5xx error rate is high
keywords: [5xx, 500, 502, 503, 504, error, errors, rate, availability, gateway, ingress, HighErrorRate, burn]
---

## Symptoms

The share of requests failing with 5xx is above the objective. Users see errors.

## Diagnose

1. Split the errors by status code. 500 is the app, 502 and 503 mean no healthy backend, 504 is a slow dependency.
2. Check whether the backends are ready.
   ```bash
   kubectl get endpointslices --namespace <namespace> --selector kubernetes.io/service-name=<service>
   ```
3. Check for a deploy in the same window.
   ```bash
   kubectl rollout history deployment/<deployment> --namespace <namespace>
   ```

## Fix

1. A deploy lines up with the spike: roll back now, find out why later.
   ```bash
   kubectl rollout undo deployment/<deployment> --namespace <namespace>
   ```
2. Backends are overloaded rather than broken: add replicas.
   ```bash
   kubectl scale deployment/<deployment> --namespace <namespace> --replicas=<count>
   ```

## Escalate

Errors continue ten minutes after a rollback, or more than one service is affected. Open an incident bridge and assign an incident commander.
