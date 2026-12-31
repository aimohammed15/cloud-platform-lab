---
id: certificate-expiry
title: TLS certificate is expiring or expired
keywords: [certificate, cert, tls, ssl, expiry, expires, expired, x509, renewal, handshake]
---

## Symptoms

Clients fail with `x509: certificate has expired` or a TLS handshake error, or a monitor warns that a certificate has few days left.

## Diagnose

1. Check what is actually being served. It can differ from what is in the vault.
   ```bash
   openssl s_client -connect <host>:443 -servername <host> </dev/null
   ```
2. Check the certificate in Key Vault and when it expires.
   ```bash
   az keyvault certificate show --vault-name <vault> --name <certificate> --query "attributes.expires"
   ```
3. If the vault has a newer certificate than the one being served, renewal worked and the reload didn't.

## Fix

1. Renewal failed: create a new version from the existing policy.
   ```bash
   az keyvault certificate create --vault-name <vault> --name <certificate> --policy @policy.json
   ```
2. Reload failed: restart whatever terminates TLS so it reads the new version.
   ```bash
   kubectl rollout restart deployment/<ingress> --namespace <namespace>
   ```

## Escalate

The issuing CA rejects the request, or the certificate is pinned by a partner. Pinned certificates need the partner told before the change.
