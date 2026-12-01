---
estimated_duration: 25m
---

# Lab: Allow One Workload Identity

Graded lab. **UNTESTED**: the files passed static checks only (`astrona validate`, `bash -n`). The lab has not been run, and the reference solution has not been proven.

The task is in `question.md`; the walkthrough is in `solution.md`.

## Run it

```sh
astrona run -c sections/section-040/module-20/labs/lab-01
astrona submit -c sections/section-040/module-20/labs/lab-01
astrona destroy ats-086-lab-040-02-01
```

## Checks

| Script | What it proves |
| --- | --- |
| `validate-allow-policy-for-shuttle.sh` | An ALLOW policy on probe names the shuttle identity |
| `validate-strict-mtls-kept.sh` | Strict mutual TLS is still in place in starfleet |
| `validate-shuttle-allowed.sh` | shuttle receives HTTP 200 from probe |
| `validate-scout-denied.sh` | scout receives HTTP 403 from probe |
