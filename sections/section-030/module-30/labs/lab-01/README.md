---
estimated_duration: 30m
---

# Lab: Redirect HTTP To HTTPS On A Gateway

Graded lab. **UNTESTED**: the files passed static checks only (`astrona validate`, `bash -n`). The lab has not been run, and the reference solution has not been proven.

The task is in `question.md`; the walkthrough is in `solution.md`.

## Run it

```sh
astrona run -c sections/section-030/module-30/labs/lab-01
astrona submit -c sections/section-030/module-30/labs/lab-01
astrona destroy ats-086-lab-030-03-01
```

## Checks

| Script | What it proves |
| --- | --- |
| `validate-http-listener.sh` | The Gateway has an HTTP listener on port 80 and keeps its HTTPS listener |
| `validate-redirect-route-accepted.sh` | An HTTPRoute with a RequestRedirect filter is accepted on the http listener |
| `validate-http-redirects.sh` | A plain HTTP request gets status 301 and a Location on https |
| `validate-https-still-works.sh` | The HTTPS request still returns 200 |
