---
estimated_duration: 25m
---

# Lab: Allow One HTTP Path With CiliumNetworkPolicy

Graded lab. **UNTESTED**: the files passed static checks only (`astrona validate`, `bash -n`). The lab has not been run, and the reference solution has not been proven.

The task is in `question.md`; the walkthrough is in `solution.md`.

## Run it

```sh
astrona run -c sections/section-010/module-30/labs/lab-01
astrona submit -c sections/section-010/module-30/labs/lab-01
astrona destroy ats-086-lab-010-03-01
```

## Checks

| Script | What it proves |
| --- | --- |
| `validate-policy-exists.sh` | A CiliumNetworkPolicy named probe-l7 exists in starfleet |
| `validate-healthz-allowed.sh` | shuttle receives HTTP 200 from /healthz |
| `validate-version-denied.sh` | shuttle receives HTTP 403 from /version |
| `validate-drifter-blocked.sh` | drifter cannot reach the probe Service |
