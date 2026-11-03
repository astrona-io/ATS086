---
estimated_duration: 20m
---

# Lab: Grant Least-Privilege Pod Access

Graded lab. **UNTESTED**: the files passed static checks only (`astrona validate`, `bash -n`). The lab has not been run, and the reference solution has not been proven.

The task is in `question.md`; the walkthrough is in `solution.md`.

## Run it

```sh
astrona run -c sections/section-040/module-03/labs/lab-01
astrona submit -c sections/section-040/module-03/labs/lab-01
astrona destroy ats-086-lab-040-03-01
```

## Checks

| Script | What it proves |
| --- | --- |
| `validate-shuttle-can-list-pods.sh` | The ServiceAccount shuttle can list pods in starfleet |
| `validate-shuttle-is-limited.sh` | shuttle cannot list pods in outpost or read secrets in starfleet |
| `validate-scout-has-no-access.sh` | The ServiceAccount scout cannot list pods |
| `validate-pod-call-returns-200.sh` | The shuttle pod lists pods with its mounted token and gets HTTP 200 |
