---
estimated_duration: 25m
---

# Lab: Find And Fix A Broken NetworkPolicy

Graded lab. **UNTESTED**: the files passed static checks only (`astrona validate`, `bash -n`). The lab has not been run, and the reference solution has not been proven.

The task is in `question.md`; the walkthrough is in `solution.md`.

## Run it

```sh
astrona run -c sections/section-010/module-40/labs/lab-01
astrona submit -c sections/section-010/module-40/labs/lab-01
astrona destroy ats-086-lab-010-04-01
```

## Checks

| Script | What it proves |
| --- | --- |
| `validate-default-deny-kept.sh` | The policy default-deny-ingress still exists |
| `validate-shuttle-reaches-probe.sh` | shuttle receives HTTP 200 from the probe Service |
| `validate-drifter-blocked.sh` | drifter cannot reach the probe Service |
| `validate-allow-policy-fixed.sh` | allow-shuttle-to-probe allows app=shuttle on TCP 9898 |
