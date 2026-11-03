---
estimated_duration: 30m
---

# Lab: Terminate TLS On A Gateway

Graded lab. **UNTESTED**: the files passed static checks only (`astrona validate`, `bash -n`). The lab has not been run, and the reference solution has not been proven.

The task is in `question.md`; the walkthrough is in `solution.md`.

## Run it

```sh
astrona run -c sections/section-030/module-01/labs/lab-01
astrona submit -c sections/section-030/module-01/labs/lab-01
astrona destroy ats-086-lab-030-01-01
```

## Checks

| Script | What it proves |
| --- | --- |
| `validate-gateway-https-terminate.sh` | Gateway bridge has an HTTPS listener that terminates TLS with bridge-tls |
| `validate-gateway-programmed.sh` | The Gateway is programmed and its certificate reference resolves |
| `validate-httproute-accepted.sh` | HTTPRoute bridge is accepted by the Gateway and sends traffic to probe |
| `validate-https-request-works.sh` | shuttle reaches probe over HTTPS through the Gateway |
