# Repair Mutual TLS And Open A Metrics Port

Istio runs in sidecar mode. The namespace `starfleet-086-040-01-02` requires strict mutual TLS through the PeerAuthentication `default`. The Service `probe` serves the application on port 9898 and metrics on port 9797. Since someone created the DestinationRule `probe`, `shuttle` gets HTTP 503 from `probe`. A metrics collector without a sidecar, the pod `drifter` in `outpost-086-040-01-02`, must read `/metrics` on port 9797.

1. Repair the DestinationRule `probe` so that clients use Istio mutual TLS (`ISTIO_MUTUAL`). Then `shuttle` must get HTTP 200 from `http://probe.starfleet-086-040-01-02:9898/healthz`.
2. Create a PeerAuthentication named `probe-metrics` in `starfleet-086-040-01-02` for the pods labelled `app: probe`. It keeps the mode `STRICT` for the workload and sets port 9797 to `PERMISSIVE`.
3. Make sure `drifter` gets HTTP 200 from `http://probe.starfleet-086-040-01-02:9797/metrics`.
4. Make sure `drifter` still has its plain connection to port 9898 reset.

Do not change or delete the PeerAuthentication `default`. Do not change the workloads.
