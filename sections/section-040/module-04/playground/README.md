# End-User Authentication With JWT (Playground)

- **Slug:** ats-086-playground-040-04
- **Type:** Astrona playground. A clean environment with no task and no grading. UNTESTED: static checks only.

The namespace `starfleet` is injected and runs `probe`, `shuttle` and `scout`. The ConfigMap `jwt-demo` holds a public key set (`jwks`) and a signed token (`token`). The namespace `outpost` runs `drifter` without a sidecar.

## Run it

```sh
astrona run -c sections/section-040/module-04/playground
astrona destroy ats-086-playground-040-04
```
