---
id: image-pull-failure
title: Pod can't pull its image
keywords: [imagepullbackoff, errimagepull, image, pull, registry, acr, manifest, tag, acrpull]
---

## Symptoms

Pods sit in `ImagePullBackOff` or `ErrImagePull`. Running pods are fine, but new ones can't start, so scale-out and node replacement are broken.

## Diagnose

1. Read the exact pull error. "not found" is a bad tag, "unauthorized" is a missing role, a timeout is networking.
   ```bash
   kubectl get events --namespace <namespace> --field-selector reason=Failed --sort-by=.lastTimestamp
   ```
2. Check that the tag exists.
   ```bash
   az acr repository show-tags --name <registry> --repository <repository> --orderby time_desc --top 10
   ```
3. Check that the cluster can reach the registry and has pull rights.
   ```bash
   az aks check-acr --resource-group <rg> --name <cluster> --acr <registry>.azurecr.io
   ```

## Fix

1. Bad tag: roll back to the last image that worked.
   ```bash
   kubectl rollout undo deployment/<deployment> --namespace <namespace>
   ```
2. Missing role: restore the AcrPull assignment through Terraform so the fix isn't lost on the next apply.

## Escalate

The tag exists and the role is in place but pulls time out. Check the registry's private endpoint and DNS with the network team.
