# Authorizing Workload Identity (Playground)

- **Slug:** ats-086-playground-040-02
- **Type:** Astrona playground. A clean environment with no task and no grading. UNTESTED: static checks only.

Istio 1.30.7 runs in sidecar mode. `starfleet` requires strict mutual TLS. No AuthorizationPolicy exists yet.

## Run it

```sh
astrona run -c sections/section-040/module-20/playground
astrona destroy ats-086-playground-040-02
```
