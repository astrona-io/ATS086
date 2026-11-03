---
draft: true
exam_objectives:
- Managing TLS Certificates for Gateway API
---
# Redirect HTTP To HTTPS On A Gateway

Solve this question on: `terminal`

Envoy Gateway runs in the cluster with the GatewayClass `eg`. The namespace `starfleet` runs the Service `probe`, the client pod `shuttle`, the Secret `bridge-tls`, the Gateway `bridge` with an HTTPS listener on port 443, and the HTTPRoute `bridge` that serves `probe`. Users who type `http://bridge.example.test` get no answer. Redirect them to HTTPS.

Connect to the cluster first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-lab-030-03-01)"
```

1. Add a listener named `http` on port 80 with the protocol `HTTP` and the host name `bridge.example.test` to the Gateway `bridge`. Keep the `https` listener. Only routes from the same namespace may attach.
2. Create an HTTPRoute named `bridge-redirect` in `starfleet` that attaches to the listener `http` only and redirects every request to the scheme `https` with status 301.
3. When you finish, a plain HTTP request to `bridge.example.test` must return 301 with a `Location` on `https://bridge.example.test`, and the HTTPS request must still return HTTP 200, when the name is resolved to the address of the proxy Service.

Do not change the Secret or the workloads.
