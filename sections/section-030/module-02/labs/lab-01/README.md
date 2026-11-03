---
estimated_duration: 35m
---

# Lab: Issue A Gateway Certificate With cert-manager

Graded lab. **UNTESTED**: the files passed static checks only (`astrona validate`, `bash -n`). The lab has not been run, and the reference solution has not been proven.

The task is in `question.md`; the walkthrough is in `solution.md`.

## Run it

```sh
astrona run -c sections/section-030/module-02/labs/lab-01
astrona submit -c sections/section-030/module-02/labs/lab-01
astrona destroy ats-086-lab-030-02-01
```

## Checks

| Script | What it proves |
| --- | --- |
| `validate-gateway-annotated.sh` | Gateway bridge asks cert-manager for a certificate from starfleet-ca |
| `validate-certificate-ready.sh` | cert-manager issued a ready Certificate for the Gateway |
| `validate-secret-is-tls.sh` | The Secret bridge-tls holds a certificate and a key |
| `validate-https-with-ca-issuer.sh` | shuttle reaches probe over HTTPS and the certificate comes from starfleet-ca |
