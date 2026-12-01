# Require Strict Mutual TLS

Istio runs in sidecar mode. The namespace `starfleet-086-040-01-01` is injected and runs the Service `probe` (port 9898) and the client pods `shuttle` and `scout`. The pod `scout` was created with the label `sidecar.istio.io/inject: "false"`, so it has no sidecar. The pod `drifter` in `outpost-086-040-01-01` has no sidecar either. The mesh accepts plain connections today.

1. Create a PeerAuthentication named `default` in `starfleet-086-040-01-01` that covers the whole namespace and sets the mutual TLS mode to `STRICT`.
2. Make sure `shuttle` still gets HTTP 200 from `http://probe.starfleet-086-040-01-01:9898/healthz`.
3. Recreate the pod `scout` with a sidecar, so it also gets HTTP 200 from `probe`. Keep its name, its label `app: scout` and its service account `scout`.
4. Make sure `drifter` can no longer reach `probe`: its plain connection must be reset.

Do not create any other PeerAuthentication. Do not change `probe`, `shuttle` or `drifter`.
