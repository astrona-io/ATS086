# Pod Identity With ServiceAccount Tokens And RBAC (Playground)

- **Slug:** ats-086-playground-040-03
- **Type:** Astrona playground. A clean environment with no task and no grading. UNTESTED: static checks only.

The namespace `starfleet` has the ServiceAccounts `shuttle` and `scout` with one client pod each. No Role or RoleBinding exists.

## Run it

```sh
astrona run -c sections/section-040/module-03/playground
astrona destroy ats-086-playground-040-03
```
