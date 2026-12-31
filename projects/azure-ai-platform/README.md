# azure-ai-platform

A private platform for running AI workloads on Azure: AKS, Azure OpenAI, Key Vault and a container registry, with no public endpoints and no stored credentials.

## What you get

| Concern | How it's handled | Where |
|---|---|---|
| Network | Every service is private. One NAT gateway gives a single outbound IP. Private endpoints accept HTTPS from the cluster's nodes and nothing else | [network](modules/network/main.tf), [private-endpoint](modules/private-endpoint/main.tf) |
| Identity | Azure OpenAI's API keys are switched off. Each app signs in as its own Kubernetes service account, with access to one resource at a time | [workload-identity](modules/workload-identity/main.tf), [openai](modules/openai/main.tf) |
| Cluster | Private API server, Entra ID sign-in only, separate node pools for system and apps, automatic patching in a weekend window | [aks](modules/aks/main.tf) |
| Governance | Azure Policy rejects untagged or public resources. Budget alerts go out on *forecast* spend, while there's still time to act | [governance](modules/governance/main.tf) |
| Mistakes | Bad inputs fail before Azure sees them. For example, prod can't use fewer than three zones or the free AKS tier | [variables.tf](stacks/ai-platform/variables.tf) |

## Test it for free

```bash
make test-terraform   # from the repo root, needs Terraform 1.9 or newer
```

The 30 tests use the real Azure provider with a simulated Azure behind it. They cover the rules that matter: nothing is public, no API keys, roles stay narrow, model versions are pinned, and every tag that policy demands is present.

What a simulated Azure can't show is quota, regional availability or how long things take. Those need a real subscription.

## Deploy it

> **This creates billable Azure resources.** The cluster, NAT gateway, premium registry and private endpoints cost money every hour, even when idle. Run `terragrunt destroy` when you're done.

```bash
export ARM_SUBSCRIPTION_ID=... ARM_TENANT_ID=...
export TF_STATE_STORAGE_ACCOUNT=...   # an existing storage account for state
export AKS_ADMIN_GROUP_ID=...         # the Entra ID group that administers the cluster

cd live/dev/ai-platform
terragrunt plan
terragrunt apply
terragrunt output -raw helm_values > values.azure.yaml   # settings for incident-copilot's Helm chart
```

The API server is private, so `helm` and `kubectl` need to run from inside the network, or through `az aks command invoke`.

## Layout

```
modules/     small building blocks, each with its own tests
stacks/      ai-platform puts the modules together
live/        dev and prod settings. Terragrunt fills in the shared parts from root.hcl
```

dev and prod run the same code and differ only in settings:

| | dev | prod |
|---|---|---|
| Zones | none pinned | 3 |
| AKS tier | Free | Standard, with an uptime SLA |
| App nodes | 1 to 2 | 3 to 12 |
| Model data processing | Global | Kept in the US |
| Log retention | 30 days | 90 days |

Model versions retire on a published schedule, so check that the one in `live/` is still current before you deploy.
