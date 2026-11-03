---
estimated_duration: 25m
---

# Lab: Isolate A Namespace With Default Deny

Graded lab. **UNTESTED**: the files passed static checks only (`astrona validate`, `bash -n`). The lab has not been run, and the reference solution has not been proven.

The task is in `question.md`; the walkthrough is in `solution.md`.

## Run it

```sh
astrona run -c sections/section-010/module-01/labs/lab-01
astrona submit -c sections/section-010/module-01/labs/lab-01
astrona destroy ats-086-lab-010-01-01
```

## Checks

| Script | What it proves |
| --- | --- |
| `validate-default-deny-exists.sh` | A policy default-deny-ingress isolates every pod in starfleet for ingress |
| `validate-shuttle-reaches-probe.sh` | shuttle receives HTTP 200 from the probe Service |
| `validate-drifter-is-blocked.sh` | drifter cannot reach the probe Service |
| `validate-policies-are-networkpolicy.sh` | No CiliumNetworkPolicy was used: the standard NetworkPolicy API enforces the rules |
