# Issuing Gateway Certificates With cert-manager (Playground)

- **Slug:** ats-086-playground-030-02
- **Type:** Astrona playground. A clean environment with no task and no grading. UNTESTED: static checks only.

Envoy Gateway and cert-manager run in the cluster. The ClusterIssuer `starfleet-ca` signs with a private CA.

## Run it

```sh
astrona run -c sections/section-030/module-02/playground
astrona destroy ats-086-playground-030-02
```
