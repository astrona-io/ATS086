# Terminating TLS On A Gateway (Playground)

- **Slug:** ats-086-playground-030-01
- **Type:** Astrona playground. A clean environment with no task and no grading. UNTESTED: static checks only.

Envoy Gateway runs with GatewayClass `eg`. The EnvoyProxy `edge-proxy` makes the proxy Service type `ClusterIP`. The Secret `bridge-tls` holds a self-signed certificate for `bridge.example.test`. The bootstrap needs `openssl` on the host.

## Run it

```sh
astrona run -c sections/section-030/module-10/playground
astrona destroy ats-086-playground-030-01
```
