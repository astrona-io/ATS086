---
exam_objectives:
- Implementing Pod-level Authentication and Authorization
---
# Starting Environment

The cluster runs Istio 1.31.4 in sidecar mode. The namespace `starfleet-086-040-01-01` has the label `istio-injection: enabled`. It runs the Deployment and Service `probe`, a podinfo web server on TCP port 9898, and the client pods `shuttle` and `scout`. Each client pod has a container named `client` with `curl` and its own service account. The pod `scout` carries the label `sidecar.istio.io/inject: "false"`, so Istio did not add a sidecar to it. The namespace `outpost-086-040-01-01` is not injected and runs the client pod `drifter`. No PeerAuthentication exists, so the mesh runs in its default permissive mode and accepts both mutual TLS and plain connections.
