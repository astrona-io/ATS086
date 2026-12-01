# Summary

Mutual TLS gives every connection a verified identity on both sides and encrypts it. In Istio sidecar mode, the proxies do this work, so the applications stay unchanged.

A namespace label makes the istiod webhook add a sidecar to each new pod. Since Istio 1.27 the proxy `istio-proxy` is a native sidecar, listed under `initContainers`. Running pods do not change; you recreate them. The identity of a workload comes from its service account and is written as a SPIFFE ID, `spiffe://cluster.local/ns/<namespace>/sa/<service account>`, into the SAN of its certificate. istio-agent creates the key in the pod, sends a CSR with the service account token to istiod, and hands the signed certificate to Envoy over SDS. The certificate lives 24 hours by default and is renewed before it expires. `istioctl proxy-config secret` shows the workload certificate and the root certificate that a proxy holds.

A PeerAuthentication sets what a sidecar accepts. `PERMISSIVE`, the default, accepts mutual TLS and plain text. `STRICT` accepts only mutual TLS and resets plain connections. `DISABLE` accepts only plain text, and `UNSET` inherits. A policy applies to the mesh from `istio-system`, to one namespace without a selector, or to selected workloads, and the narrowest scope wins. `portLevelMtls` changes the mode for single container ports and needs a selector. On the client side, a DestinationRule with `tls.mode: ISTIO_MUTUAL` uses the mesh certificates, while `DISABLE` towards a `STRICT` server ends in a 503.

Ambient mode moves layer 4 mutual TLS to ztunnel on each node and layer 7 rules to an optional waypoint. SPIRE can replace istiod as the identity provider through the SDS socket. Cilium mutual authentication, a beta feature, uses SPIRE identities and an out-of-band handshake, and does not encrypt on its own. Before you switch to strict mode, check probes, excluded ports and every caller without a sidecar.

Key facts to remember:

- Injection happens only when a pod is created.
- A SPIFFE ID is built from the trust domain, the namespace and the service account; in rules you drop the `spiffe://` prefix.
- Strict mode resets plain clients: curl prints `000`, not `403`.
- A PeerAuthentication controls what a server accepts; a DestinationRule controls what a client sends.

<!-- astrona:playground:destroy -->
