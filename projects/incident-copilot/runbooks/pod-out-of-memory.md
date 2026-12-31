---
id: pod-out-of-memory
title: Container was OOMKilled
keywords: [oom, oomkilled, memory, 137, limit, KubeContainerOOMKilled, heap, leak]
---

## Symptoms

A container is killed with reason `OOMKilled` and exit code 137. Memory use climbs to the limit and then drops to zero.

## Diagnose

1. Confirm the reason is OOMKilled and note the memory limit.
   ```bash
   kubectl describe pod <pod> --namespace <namespace>
   ```
2. Compare live usage with the limit across all replicas. One hot pod suggests skewed load; all of them suggests a leak or a limit that is too low.
   ```bash
   kubectl top pod --namespace <namespace> --containers
   ```
3. Look at the shape of the memory graph. A steady climb is a leak. A sudden step is a large request or a batch job.

## Fix

1. If the limit is simply too low, raise it. Set request equal to limit so the scheduler reserves what the pod needs.
   ```bash
   kubectl set resources deployment/<deployment> --namespace <namespace> --limits=memory=<size> --requests=memory=<size>
   ```
2. If it is a leak that came with a release, roll back.
   ```bash
   kubectl rollout undo deployment/<deployment> --namespace <namespace>
   ```

## Escalate

Memory still climbs after a rollback, or raising the limit only delays the kill. The owning team needs to take a heap profile.
