---
id: dns-resolution-failure
title: DNS lookups are failing
keywords: [dns, coredns, resolve, resolution, lookup, nxdomain, servfail, hostname, "no such host", CoreDNSDown]
---

## Symptoms

Many unrelated services fail at once with `no such host`, `NXDOMAIN` or `SERVFAIL`. Calls by IP address still work.

## Diagnose

1. Check that CoreDNS is running and not restarting.
   ```bash
   kubectl get pods --namespace kube-system --selector k8s-app=kube-dns -o wide
   ```
2. Read the CoreDNS logs for upstream timeouts.
   ```bash
   kubectl logs --namespace kube-system --selector k8s-app=kube-dns --tail=100
   ```
3. If only private endpoint names fail, check that the private DNS zone is linked to the VNet.
   ```bash
   az network private-dns link vnet list --resource-group <rg> --zone-name <zone> --output table
   ```

## Fix

1. CoreDNS is unhealthy: restart it.
   ```bash
   kubectl rollout restart deployment/coredns --namespace kube-system
   ```
2. The zone link is missing: restore it through Terraform.

## Escalate

CoreDNS is healthy and the links are in place, but upstream lookups time out. That is Azure DNS or a custom resolver, so bring in the network team.
