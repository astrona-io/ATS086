---
draft: true
exam_objectives:
- Managing TLS Certificates for Gateway API
---
# Issue A Gateway Certificate With cert-manager

Solve this question on: `terminal`

Envoy Gateway and cert-manager run in the cluster. cert-manager has its Gateway API support switched on, and the ClusterIssuer `starfleet-ca` is ready. The namespace `starfleet` runs the Service `probe` on port 9898 and the client pod `shuttle`. Publish `probe` over HTTPS with a certificate that cert-manager issues. Do not create the Secret or the Certificate yourself.

Connect to the cluster first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-lab-030-02-01)"
```

1. Create a Gateway named `bridge` in `starfleet` with the class `eg`. It needs one listener named `https` on port 443 with the host name `bridge.example.test` that terminates TLS and references the Secret name `bridge-tls`. Make cert-manager issue the certificate for it from the ClusterIssuer `starfleet-ca`.
2. Create an HTTPRoute named `bridge` in `starfleet` that attaches to the Gateway, matches the host name `bridge.example.test` and sends requests to the Service `probe` on port 9898.
3. When you finish, a ready Certificate for the Secret `bridge-tls` must exist, the Secret must hold a certificate, and `shuttle` must receive HTTP 200 over HTTPS from `https://bridge.example.test/healthz` when the name is resolved to the address of the proxy Service. The certificate issuer must be `starfleet-ca`.
