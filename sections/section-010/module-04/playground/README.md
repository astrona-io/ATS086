# Observing And Troubleshooting Policy (Playground)

- **Slug:** ats-086-playground-010-04
- **Type:** Astrona playground. A clean environment with no task and no grading. UNTESTED: static checks only.

The namespace `starfleet` has a `probe` Service, a `shuttle` client and no policy. The namespace `outpost` has a `drifter` client. Hubble is enabled in the agents.

## Run it

```sh
astrona run -c sections/section-010/module-04/playground
astrona destroy ats-086-playground-010-04
```
