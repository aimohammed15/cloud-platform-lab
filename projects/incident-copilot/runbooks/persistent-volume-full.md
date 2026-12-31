---
id: persistent-volume-full
title: Persistent volume is almost full
keywords: [disk, volume, pvc, storage, full, space, filling, KubePersistentVolumeFillingUp, enospc, "no space left on device"]
---

## Symptoms

A volume is above 90% used or is forecast to fill within hours. Writes fail with `no space left on device`.

## Diagnose

1. Find the claim, its size and its storage class.
   ```bash
   kubectl get pvc --namespace <namespace>
   ```
2. Check that the storage class allows expansion.
   ```bash
   kubectl get storageclass
   ```
3. Work out what is growing. Logs and temporary files are worth deleting. Data isn't.

## Fix

1. Expand the claim. Azure managed disks can grow but never shrink, so pick the size deliberately.
   ```bash
   kubectl patch pvc <claim> --namespace <namespace> --patch '{"spec":{"resources":{"requests":{"storage":"<size>"}}}}'
   ```
2. If logs filled it, fix rotation as well, or this alert will be back.

## Escalate

The volume is already full and holds a database. Stop and page the database team: some engines corrupt data if they are restarted with no free space.
