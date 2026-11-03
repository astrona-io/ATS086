---
estimated_duration: 30m
---

# Lab: Enable WireGuard Strict Mode

Graded lab. **UNTESTED**: the files passed static checks only (`astrona validate`, `bash -n`). The lab has not been run, and the reference solution has not been proven.

The task is in `question.md`; the walkthrough is in `solution.md`.

## Run it

```sh
astrona run -c sections/section-020/module-03/labs/lab-01
astrona submit -c sections/section-020/module-03/labs/lab-01
astrona destroy ats-086-lab-020-03-01
```

## Checks

| Script | What it proves |
| --- | --- |
| `validate-wireguard-enabled.sh` | Every Cilium agent reports Wireguard encryption |
| `validate-strict-mode-values.sh` | The Helm release has strict mode enabled for 10.244.0.0/16 |
| `validate-shuttle-reaches-probe.sh` | shuttle still receives HTTP 200 from probe |
| `validate-agents-ready.sh` | Every Cilium agent pod is ready after the change |
