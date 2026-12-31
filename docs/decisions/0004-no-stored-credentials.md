# 4. No stored credentials

**Decision.** Services prove who they are with short-lived tokens. Azure OpenAI's API keys are switched off completely, not just unused.

**How it works.** Kubernetes gives the pod a signed token saying which service account it runs as. Entra ID trusts exactly that service account and swaps the token for an Azure one that expires on its own. The identity can call models and read secrets, and nothing else.

**Why.** A key can be copied, committed or forgotten. With no key, there's nothing to leak or rotate. Azure Policy also blocks anyone from switching keys back on.

**What it costs.** More moving parts to understand and debug than one environment variable. Local development needs either `az login` or a local model.

**The exception.** Alert senders present a shared token, because not every monitoring tool can use Entra ID. It lives in Key Vault.
