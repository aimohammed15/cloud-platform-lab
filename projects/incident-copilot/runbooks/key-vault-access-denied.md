---
id: key-vault-access-denied
title: Workload is denied access to Key Vault
keywords: [keyvault, vault, secret, secrets, forbidden, 403, denied, rbac, identity, permission, ForbiddenByRbac, ForbiddenByConnection]
---

## Symptoms

An app logs `403 Forbidden` from Key Vault, or pods hang in `ContainerCreating` because the secrets driver can't mount a secret.

## Diagnose

1. Read the inner error code. `ForbiddenByRbac` is a missing role. `ForbiddenByConnection` means the call arrived over the public network.
   ```bash
   kubectl get events --namespace <namespace> --field-selector reason=FailedMount
   ```
2. List the roles the workload's identity holds on the vault.
   ```bash
   az role assignment list --assignee <client-id> --scope <vault-resource-id> --output table
   ```
3. Check that the service account carries the right client ID.
   ```bash
   kubectl get serviceaccount <name> --namespace <namespace> -o yaml
   ```

## Fix

1. Missing role: restore "Key Vault Secrets User" through Terraform. A new assignment can take several minutes to take effect.
2. Wrong client ID or a changed role: restart the pods so they request a fresh token.
   ```bash
   kubectl rollout restart deployment/<deployment> --namespace <namespace>
   ```

## Escalate

The role and identity are both right but access is still denied. Ask the identity team about conditional access or a recent tenant change. Do not re-enable public access as a workaround.
