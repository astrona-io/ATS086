---
exam_objectives:
- Implementing Pod-level Authentication and Authorization
---
# Starting Environment

The cluster runs Istio 1.31.4 in sidecar mode. The namespace `starfleet-086-040-02-02` is injected and has the PeerAuthentication `default` with the mode `STRICT`. It runs the Deployment and Service `probe`, a podinfo web server on TCP port 9898 with the pod label `app: probe`, and the client pods `shuttle` and `scout`. Each client pod has a sidecar and a container named `client` with `curl`. podinfo answers `GET /`, `GET /version`, `GET /env` and `GET /headers` with HTTP 200. No AuthorizationPolicy exists.
