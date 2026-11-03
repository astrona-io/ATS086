---
estimated_duration: 60m
---

# Lab: Network Policy Capstone

Graded lab. **UNTESTED**: the files passed static checks only (`astrona validate`, `bash -n`). The lab has not been run, and the reference solution has not been proven.

The task is in `question.md`; the walkthrough is in `solution.md`.

## Run it

```sh
astrona run -c sections/section-010/capstone/labs/lab-01
astrona submit -c sections/section-010/capstone/labs/lab-01
astrona destroy ats-086-lab-010-cap
```

## Checks

| Script | What it proves |
| --- | --- |
| `validate-default-deny-all.sh` | A policy default-deny-all isolates ingress and egress of every pod in starfleet |
| `validate-shuttle-reaches-probe.sh` | shuttle receives HTTP 200 from the probe Service |
| `validate-auditor-reaches-probe-drifter-blocked.sh` | auditor in outpost reaches probe and drifter in outpost does not |
| `validate-shuttle-blocked-from-ledger.sh` | shuttle cannot reach the ledger Service |
