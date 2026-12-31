---
id: pod-crash-loop
title: Pod is in CrashLoopBackOff
keywords: [crashloopbackoff, crash, crashing, restart, restarts, restarting, exit, KubePodCrashLooping, backoff]
---

## Symptoms

A container starts, exits and is restarted with a growing delay. The restart count climbs. Status shows `CrashLoopBackOff`.

## Diagnose

1. Get the exit code and last state. Exit code 1 is usually the app, 137 is a kill (see the out-of-memory runbook), 127 is a missing binary.
   ```bash
   kubectl describe pod <pod> --namespace <namespace>
   ```
2. Read the logs from the crashed container, not the one that just started.
   ```bash
   kubectl logs <pod> --namespace <namespace> --previous --tail=100
   ```
3. Check whether this began with a deploy.
   ```bash
   kubectl rollout history deployment/<deployment> --namespace <namespace>
   ```

## Fix

1. If it began with a deploy, roll back first and investigate second.
   ```bash
   kubectl rollout undo deployment/<deployment> --namespace <namespace>
   ```
2. If a config or secret changed, correct it and restart the deployment to pick it up.
   ```bash
   kubectl rollout restart deployment/<deployment> --namespace <namespace>
   ```

## Escalate

The previous version crashes too. The cause is then something shared, such as a dependency, a secret or the node, so bring in that team.
