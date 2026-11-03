---
estimated_duration: 50m
---

# Lab: Gateway Certificate Capstone

Graded lab. **UNTESTED**: the files passed static checks only (`astrona validate`, `bash -n`). The lab has not been run, and the reference solution has not been proven.

The task is in `question.md`; the walkthrough is in `solution.md`.

## Run it

```sh
astrona run -c sections/section-030/capstone/labs/lab-01
astrona submit -c sections/section-030/capstone/labs/lab-01
astrona destroy ats-086-lab-030-cap
```

## Checks

| Script | What it proves |
| --- | --- |
| `validate-certificate-ready-in-vault.sh` | A ready Certificate in vault issues bridge-tls from starfleet-ca |
| `validate-reference-grant.sh` | A ReferenceGrant in vault lets Gateways from starfleet use Secrets |
| `validate-gateway-resolves-secret-in-vault.sh` | The Gateway uses the Secret in vault and is programmed |
| `validate-https-with-ca-issuer.sh` | shuttle reaches probe over HTTPS and the certificate comes from starfleet-ca |
