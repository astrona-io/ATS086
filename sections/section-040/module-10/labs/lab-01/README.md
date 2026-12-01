---
estimated_duration: 25m
---

# Lab: Require Strict Mutual TLS

Graded lab. **UNTESTED**: the files passed static checks only (`astrona validate`, `bash -n`). The lab has not been run, and the reference solution has not been proven.

The task is in `question.md`; the walkthrough is in `solution.md`.

## Run it

```sh
astrona run -c sections/section-040/module-10/labs/lab-01
astrona submit -c sections/section-040/module-10/labs/lab-01
astrona destroy ats-086-lab-040-01-01
```

## Checks

| Script | What it proves |
| --- | --- |
| `validate-peerauthentication-strict.sh` | starfleet has a PeerAuthentication that requires STRICT mutual TLS |
| `validate-probe-has-sidecar.sh` | The probe pod still runs with its sidecar |
| `validate-mesh-client-reaches-probe.sh` | shuttle in the mesh receives HTTP 200 from probe |
| `validate-plain-client-refused.sh` | drifter without a sidecar cannot reach probe |
