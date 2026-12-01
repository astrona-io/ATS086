# Ambient Mode, SPIRE And Cilium

Sidecars are one way to give each workload an identity and mutual TLS. This page compares three other ways that you meet in real clusters. Each one keeps the idea of a SPIFFE ID per workload but moves the work to another place. The playground uses sidecars, so this page only reads; you do not install anything.

## Ambient mode: ztunnel and waypoints

In ambient mode, no proxy runs inside the application pod. You add a namespace to the mesh with the label `istio.io/dataplane-mode=ambient` instead of `istio-injection=enabled`, and the pods do not restart. A node agent called ztunnel (zero trust tunnel) runs on every node as a DaemonSet. It handles layer 4, the TCP connection: it holds a certificate for each service account that has pods on its node and carries the traffic between nodes over mutual TLS. Layer 7 features, such as rules on HTTP methods or paths, need a waypoint: an Envoy proxy that you deploy for a namespace or a service account, and that traffic passes only when you ask for it. The SPIFFE IDs, PeerAuthentication and AuthorizationPolicy rules on `principals` or `namespaces` work the same way and are enforced by ztunnel. A rule on HTTP fields is enforced only by a waypoint.

Look at the label that selects the mode in the playground:

```sh
kubectl get namespace starfleet --show-labels
```

The output shows `istio-injection=enabled` and no ambient label, so this namespace uses sidecars.

## SPIRE as the identity provider

SPIRE (the SPIFFE Runtime Environment) is a separate project that issues SPIFFE IDs. It runs a server and an agent on each node. The agent checks a workload by facts the node can see, such as the pod's namespace and service account, before it hands out an identity. Istio can use SPIRE instead of its own CA. The SPIRE agent serves certificates over the same SDS API that Envoy uses, through a Unix socket that is mounted into each pod. istio-agent then passes the SPIRE certificate to Envoy and does not ask istiod for one. The trust domain of SPIRE must match the trust domain of the mesh. Teams pick SPIRE when they want one identity system for workloads inside and outside Kubernetes.

## Cilium mutual authentication

Cilium is a CNI plugin, the network plugin of the cluster. Its mutual authentication feature is beta. Cilium uses SPIRE to give each Cilium identity a certificate. When a network policy requires authentication, the Cilium agents on the two nodes run a mutual TLS handshake between them, out of band: the handshake is separate from the traffic, and after it succeeds the packets of the connection flow without TLS. The feature does not encrypt traffic. For encryption you also turn on Cilium's WireGuard or IPsec transparent encryption. Because it works at layer 3 and 4, it has no HTTP-level rules like an Istio AuthorizationPolicy.

![Diagram: where identity and mTLS live in sidecar mode (Envoy in each pod), ambient mode (ztunnel per node plus an optional waypoint) and Cilium (agent per node with SPIRE)](images/identity-data-planes.svg)

## Common pitfalls

> [!WARNING]
> - **Writing HTTP rules in ambient mode without a waypoint.** ztunnel works at layer 4 and does not enforce them.
> - **Labelling one namespace for both modes.** Choose one data plane mode per namespace.
> - **Expecting Cilium mutual authentication to encrypt.** It authenticates only. Add WireGuard or IPsec for encryption.
> - **Mixing trust domains.** With SPIRE, the trust domain in SPIRE and in Istio must be the same, or principals never match.
