---
exam_objectives:
- Implementing Pod-level Authentication and Authorization
---
# Starting Environment

The cluster runs Istio 1.31.4 in sidecar mode. The namespace `starfleet-086-040-01-02` is injected and has the PeerAuthentication `default`, which sets the mode `STRICT` for the whole namespace. It runs the Deployment and Service `probe`, a podinfo web server with the application on TCP port 9898 (port name `http`) and metrics on TCP port 9797 (port name `http-metrics`), and the client pod `shuttle` with a sidecar. The DestinationRule `probe` sets `trafficPolicy.tls.mode: DISABLE` for the host of the probe Service, so the sidecar of `shuttle` sends plain text. The namespace `outpost-086-040-01-02` is not injected and runs the client pod `drifter`. Each client pod has a container named `client` with `curl`.
