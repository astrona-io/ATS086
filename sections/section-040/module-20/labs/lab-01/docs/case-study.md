---
exam_objectives:
- Implementing Pod-level Authentication and Authorization
---
# Starting Environment

The cluster runs Istio 1.31.4 in sidecar mode. The namespace `starfleet-086-040-02-01` is injected and has the PeerAuthentication `default` with the mode `STRICT`. It runs the Deployment and Service `probe`, a podinfo web server on TCP port 9898 with the pod label `app: probe`, and the client pods `shuttle` and `scout`. Each client pod has a sidecar, a container named `client` with `curl`, and its own service account with the same name. No AuthorizationPolicy exists, so every mesh client can call `probe`.
