# HTTPS Redirects, Several Hostnames And Certificate Checks (Playground)

- **Slug:** ats-086-playground-030-03
- **Type:** Astrona playground. A clean environment with no task and no grading. UNTESTED: static checks only.

The namespace `starfleet` has a `probe` Service, a `shuttle` client, two certificate Secrets and a Gateway `bridge` with an HTTPS listener.

## Run it

```sh
astrona run -c sections/section-030/module-03/playground
astrona destroy ats-086-playground-030-03
```
