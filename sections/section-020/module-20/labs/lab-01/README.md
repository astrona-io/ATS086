---
estimated_duration: 30m
---

# Lab: Enable Node-To-Node Encryption

Graded lab. **UNTESTED**: the files passed static checks only (`astrona validate`, `bash -n`). The lab has not been run, and the reference solution has not been proven.

The task is in `question.md`; the walkthrough is in `solution.md`.

## Run it

```sh
astrona run -c sections/section-020/module-20/labs/lab-01
astrona submit -c sections/section-020/module-20/labs/lab-01
astrona destroy ats-086-lab-020-02-01
```

## Checks

| Script | What it proves |
| --- | --- |
| `validate-node-encryption-enabled.sh` | The Cilium ConfigMap enables node encryption |
| `validate-wireguard-still-enabled.sh` | WireGuard pod encryption stays enabled |
| `validate-agents-report-wireguard.sh` | Every Cilium agent reports Wireguard encryption |
| `validate-cross-node-traffic-works.sh` | shuttle reaches probe on another node |
