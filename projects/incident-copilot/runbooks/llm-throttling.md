---
id: llm-throttling
title: Azure OpenAI is throttling requests
keywords: [openai, llm, model, tokens, token, tpm, quota, 429, throttled, "too many requests", deployment, ptu]
---

## Symptoms

Calls to the model deployment return `429 Too Many Requests`. Features that depend on the model are slow or have switched to their fallback.

## Diagnose

1. Compare the deployment's token quota with current use.
   ```bash
   az cognitiveservices account deployment list --resource-group <rg> --name <account> --output table
   ```
2. See how much quota is left in the region.
   ```bash
   az cognitiveservices usage list --location <region> --output table
   ```
3. Find the caller. One batch job sharing the deployment with live traffic is the usual cause.

## Fix

1. Stop or slow the batch job. This is faster than getting more quota.
2. Raise the deployment's capacity through Terraform (`model_deployments.<name>.capacity`) if the region has quota left.

## Escalate

The region is out of quota. Request an increase, and move batch work to its own deployment so it can't starve live traffic again.
