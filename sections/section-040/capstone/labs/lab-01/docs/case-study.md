---
exam_objectives:
- Implementing Pod-level Authentication and Authorization
---
# Starting Environment

The cluster runs Istio 1.31.4 in sidecar mode. The namespace `starfleet-086-040-cap` is injected and runs the Deployment and Service `probe`, a podinfo web server on TCP port 9898 with the pod label `app: probe`, and the client pods `shuttle` and `scout`. Each of them has a sidecar and its own service account of the same name. The namespace `outpost-086-040-cap` is not injected and runs the client pod `drifter`. Each client pod has a container named `client` with `curl`. No PeerAuthentication and no AuthorizationPolicy exist, so the mesh accepts plain connections and every caller is allowed.
