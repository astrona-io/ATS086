---
draft: true
exam_objectives:
- Managing TLS Certificates for Gateway API
---
# Terminate TLS On A Gateway

Solve this question on: `terminal`

Envoy Gateway runs in the cluster with the GatewayClass `eg`. The namespace `starfleet` runs the Service `probe` on port 9898, the client pod `shuttle` and the Secret `bridge-tls`, which holds a certificate for `bridge.example.test`. Publish `probe` over HTTPS.

Connect to the cluster first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-lab-030-01-01)"
```

1. Create a Gateway named `bridge` in `starfleet` with the class `eg`. It needs one listener named `https` on port 443 with the host name `bridge.example.test` that terminates TLS with the Secret `bridge-tls`. Only routes from the same namespace may attach.
2. Create an HTTPRoute named `bridge` in `starfleet` that attaches to the Gateway, matches the host name `bridge.example.test` and sends requests to the Service `probe` on port 9898.
3. When you finish, the Gateway must be programmed with no unresolved reference, the route must be accepted, and `shuttle` must receive HTTP 200 over HTTPS from `https://bridge.example.test/healthz` when the name is resolved to the address of the proxy Service.

Do not change the Secret or the workloads.
