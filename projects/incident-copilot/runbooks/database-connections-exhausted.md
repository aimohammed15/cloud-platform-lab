---
id: database-connections-exhausted
title: Database is out of connections
keywords: [database, postgres, postgresql, sql, connection, connections, pool, "too many clients", exhausted, active_connections]
---

## Symptoms

Apps log `too many clients already` or time out waiting for a pooled connection. Database CPU is often low, because the work can't get in.

## Diagnose

1. Compare active connections with the server's limit.
   ```bash
   az postgres flexible-server parameter show --resource-group <rg> --server-name <server> --name max_connections
   ```
2. Multiply replicas by pool size. If the product is above the limit, a scale-out caused this.
   ```bash
   kubectl get deployment --namespace <namespace>
   ```
3. Look for sessions that are idle in a transaction. They hold a connection and do nothing.

## Fix

1. A scale-out caused it: cap the replicas while you fix the pool size.
   ```bash
   kubectl scale deployment/<deployment> --namespace <namespace> --replicas=<count>
   ```
2. Leaked sessions caused it: restart the app that holds them to release them.
   ```bash
   kubectl rollout restart deployment/<deployment> --namespace <namespace>
   ```

## Escalate

Connections stay at the limit after the app is scaled down. Page the database team before raising max_connections, because that needs a server restart.
