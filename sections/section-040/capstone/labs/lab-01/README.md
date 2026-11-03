---
estimated_duration: 45m
---

# Lab: Workload Identity Capstone

Graded lab. **UNTESTED**: the files passed static checks only (`astrona validate`, `bash -n`). The lab has not been run, and the reference solution has not been proven.

The task is in `question.md`; the walkthrough is in `solution.md`.

## Run it

```sh
astrona run -c sections/section-040/capstone/labs/lab-01
astrona submit -c sections/section-040/capstone/labs/lab-01
astrona destroy ats-086-lab-040-cap
```

## Checks

| Script | What it proves |
| --- | --- |
| `validate-strict-mtls.sh` | starfleet requires STRICT mutual TLS |
| `validate-policy-shuttle-get.sh` | An ALLOW policy allows only the shuttle identity with the GET method |
| `validate-shuttle-get-ok-post-denied.sh` | shuttle GET returns 200 and shuttle POST returns 403 |
| `validate-scout-and-drifter-refused.sh` | scout receives 403 and drifter cannot connect |
