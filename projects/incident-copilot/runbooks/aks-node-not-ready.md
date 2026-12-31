---
id: aks-node-not-ready
title: AKS node is NotReady
keywords: [node, notready, kubelet, vmss, nodepool, KubeNodeNotReady, NodeNotReady, unreachable]
---

## Symptoms

A node reports `NotReady` or `Unknown`. Pods on it are evicted or stuck in `Terminating`. The kubelet has stopped posting node status.

## Diagnose

1. Find the affected nodes and how long they have been down.
   ```bash
   kubectl get nodes -o wide
   ```
2. Read the node's conditions. Look for MemoryPressure, DiskPressure, PIDPressure or "kubelet stopped posting node status".
   ```bash
   kubectl describe node <node>
   ```
3. Check whether an upgrade or a scale operation is in progress before assuming a fault.
   ```bash
   az aks show --resource-group <rg> --name <cluster> --query "{state:provisioningState,power:powerState.code}"
   ```

## Fix

1. Cordon the node so nothing new lands on it.
   ```bash
   kubectl cordon <node>
   ```
2. Drain it. This respects PodDisruptionBudgets, so it can wait if a budget is already at its limit.
   ```bash
   kubectl drain <node> --ignore-daemonsets --delete-emptydir-data --timeout=5m
   ```
3. Delete the machine and let the autoscaler replace it. This is safer than nursing a bad VM.
   ```bash
   az aks nodepool delete-machines --resource-group <rg> --cluster-name <cluster> --name <pool> --machine-names <node>
   ```

## Escalate

More than one node in the same zone is down, or a replacement node also goes NotReady. That points at the platform, not the node: open a severity A ticket with Azure support.
