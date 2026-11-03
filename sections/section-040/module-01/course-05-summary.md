---
draft: true
exam_objectives:
- Implementing Pod-level Authentication and Authorization
---
# Summary

Mutual TLS gives each connection a verified identity on both sides and encrypts it. Istio provides it through sidecar proxies, so the applications stay unchanged.

## What you learned

A namespace label makes the webhook of istiod add a sidecar to every new pod. The identity of a workload comes from its service account and is written into a short-lived certificate as a SPIFFE name. istiod checks the service account token, signs the certificate and delivers it over SDS. The sidecars set up mutual TLS between them without help from the applications.

By default, a sidecar accepts mutual TLS and plain traffic. A PeerAuthentication resource changes this. The modes are `PERMISSIVE`, `STRICT`, `DISABLE` and `UNSET`. A policy can apply to the whole mesh from `istio-system`, to one namespace or to the workloads that match a selector. The most specific scope wins.

Strict mode refuses plain connections. Clients without a sidecar fail, so every client must be in the mesh first. The check is one request from a mesh pod, which succeeds, and one from a pod without a sidecar, which fails.

- Injection happens when a pod is created.
- Each workload that needs its own identity needs its own service account.
- Strict mode refuses plain clients.
- The narrowest scope wins.

Ambient mode moves mutual TLS from sidecar proxies to the ztunnel on each node and keeps the same workload identities. Before a namespace moves to strict mode, the administrator must check probes, excluded ports and the callers that have no sidecar.

<!-- astrona:playground:destroy -->
