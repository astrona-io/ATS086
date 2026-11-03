---
estimated_duration: 45m
---

# Lab: Encryption Capstone

Graded lab. **UNTESTED**: the files passed static checks only (`astrona validate`, `bash -n`). The lab has not been run, and the reference solution has not been proven.

The task is in `question.md`; the walkthrough is in `solution.md`.

## Run it

```sh
astrona run -c sections/section-020/capstone/labs/lab-01
astrona submit -c sections/section-020/capstone/labs/lab-01
astrona destroy ats-086-lab-020-cap
```

## Checks

| Script | What it proves |
| --- | --- |
| `validate-wireguard-and-node-encryption-in-config.sh` | The ConfigMap enables WireGuard and node encryption |
| `validate-agents-report-wireguard.sh` | Every Cilium agent reports Wireguard encryption |
| `validate-public-keys-published.sh` | Every CiliumNode publishes a WireGuard public key |
| `validate-cross-node-traffic-works.sh` | shuttle reaches probe on another node |
