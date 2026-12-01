# Backend TLS, Passthrough And Client Certificates (Playground)

- **Slug:** ats-086-playground-030-04
- **Type:** Astrona playground. A clean environment with no task and no grading. UNTESTED: static checks only.

Envoy Gateway runs with GatewayClass `eg`. The Service `probe` serves HTTP on port 9898 and HTTPS on port 9899. A lab certificate authority signs the server certificates, and a second one signs the client certificate of the `shuttle` pod. The Gateway `bridge` has an HTTPS listener for `bridge.example.test`. The bootstrap needs `openssl` on the host.

## Run it

```sh
astrona run -c sections/section-030/module-40/playground
astrona destroy ats-086-playground-030-04
```
