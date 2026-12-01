# Transparent Encryption With WireGuard (Playground)

- **Slug:** ats-086-playground-020-01
- **Type:** Astrona playground. A clean environment with no task and no grading. UNTESTED: static checks only.

Cilium runs without encryption. `probe` and `shuttle` run on different nodes. The playground needs a host kernel with WireGuard support.

## Run it

```sh
astrona run -c sections/section-020/module-10/playground
astrona destroy ats-086-playground-020-01
```
