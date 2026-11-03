---
draft: true
exam_objectives:
- Managing TLS Certificates for Gateway API
---
# Gateway Certificate Capstone

Solve this question on: `terminal`

The security team keeps TLS certificates in the namespace `vault`, so that application teams cannot read the keys. Envoy Gateway and cert-manager run in the cluster, and the ClusterIssuer `starfleet-ca` is ready. The namespace `starfleet` runs the Service `probe` on port 9898 and the client pod `shuttle`. Publish `probe` over HTTPS at `bridge.example.test` with a certificate that is issued and stored in `vault`.

Connect to the cluster first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-lab-030-cap)"
```

1. Create a Certificate named `bridge-cert` in the namespace `vault` for the DNS name `bridge.example.test`. It must use the ClusterIssuer `starfleet-ca` and store its result in the Secret `bridge-tls`.
2. Allow Gateways in the namespace `starfleet` to refer to Secrets in `vault`. Create the object that does this in the right namespace.
3. Create a Gateway named `bridge` in `starfleet` with the class `eg`. It needs one listener named `https` on port 443 with the host name `bridge.example.test` that terminates TLS with the Secret `bridge-tls` from the namespace `vault`. Only routes from the same namespace may attach.
4. Create an HTTPRoute named `bridge` in `starfleet` that attaches to the Gateway, matches the host name and sends requests to the Service `probe` on port 9898.
5. When you finish, the Certificate must be ready, the Gateway must be programmed with no unresolved reference, and `shuttle` must receive HTTP 200 over HTTPS from `https://bridge.example.test/healthz` when the name is resolved to the address of the proxy Service. The certificate issuer must be `starfleet-ca`.
