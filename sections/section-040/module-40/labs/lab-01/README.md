---
estimated_duration: 30m
---

# Lab: Require A Valid JWT On A Workload

Graded lab. **UNTESTED**: the files passed static checks only (`astrona validate`, `bash -n`). The lab has not been run, and the reference solution has not been proven.

The task is in `question.md`; the walkthrough is in `solution.md`.

## Run it

```sh
astrona run -c sections/section-040/module-40/labs/lab-01
astrona submit -c sections/section-040/module-40/labs/lab-01
astrona destroy ats-086-lab-040-04-01
```

## Checks

| Script | What it proves |
| --- | --- |
| `validate-requestauthentication-exists.sh` | A RequestAuthentication for probe accepts the issuer testing@starfleet.example |
| `validate-valid-token-allowed.sh` | A request with the valid token gets HTTP 200 |
| `validate-missing-token-denied.sh` | A request with no token gets HTTP 403 |
| `validate-invalid-token-rejected.sh` | A request with an invalid token gets HTTP 401 |
