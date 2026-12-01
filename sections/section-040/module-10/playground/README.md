# Mutual TLS Between Workloads (Playground)

- **Slug:** ats-086-playground-040-01
- **Type:** Astrona playground. A clean environment with no task and no grading. UNTESTED: static checks only.

Istio 1.31.4 runs in sidecar mode. `starfleet` is injected, `outpost` is not. The mesh is in its default permissive mode.

## Run it

```sh
astrona run -c sections/section-040/module-10/playground
astrona destroy ats-086-playground-040-01
```
