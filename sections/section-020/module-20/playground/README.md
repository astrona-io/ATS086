# Node Encryption And IPsec (Playground)

- **Slug:** ats-086-playground-020-02
- **Type:** Astrona playground. A clean environment with no task and no grading. UNTESTED: static checks only.

Cilium runs with WireGuard pod encryption. Node-to-node encryption is off. The playground needs a host kernel with WireGuard support.

## Run it

```sh
astrona run -c sections/section-020/module-20/playground
astrona destroy ats-086-playground-020-02
```
