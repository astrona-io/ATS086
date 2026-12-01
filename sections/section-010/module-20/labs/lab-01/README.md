---
estimated_duration: 30m
---

# Lab: Restrict Egress To A Port And DNS

Graded lab. **UNTESTED**: the files passed static checks only (`astrona validate`, `bash -n`). The lab has not been run, and the reference solution has not been proven.

The task is in `question.md`; the walkthrough is in `solution.md`.

## Run it

```sh
astrona run -c sections/section-010/module-20/labs/lab-01
astrona submit -c sections/section-010/module-20/labs/lab-01
astrona destroy ats-086-lab-010-02-01
```

## Checks

| Script | What it proves |
| --- | --- |
| `validate-egress-policy-isolates-shuttle.sh` | A policy shuttle-egress isolates the egress of the shuttle pod |
| `validate-shuttle-reaches-probe.sh` | shuttle receives HTTP 200 from the probe Service by name |
| `validate-shuttle-blocked-from-ledger.sh` | shuttle cannot reach the ledger Service |
| `validate-dns-rule-present.sh` | The policy allows port 53 towards the kube-dns pods |
