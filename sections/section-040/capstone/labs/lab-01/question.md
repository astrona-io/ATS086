# Workload Identity Capstone

Istio runs in sidecar mode. The namespace `starfleet-086-040-cap` is injected and runs the Service `probe` (pod label `app: probe`, port 9898) and the client pods `shuttle` and `scout`. The pod `drifter` in `outpost-086-040-cap` has no sidecar. Today every pod can call `probe` with any method. Lock the Service down so that only `shuttle` can read from it.

1. Create a PeerAuthentication named `default` that requires strict mutual TLS for the whole namespace `starfleet-086-040-cap`.
2. Create an AuthorizationPolicy named `probe-read-only-shuttle` with the action `ALLOW` for the pods labelled `app: probe`. Every rule names only the principal of the service account `shuttle` in `starfleet-086-040-cap` and only the method `GET`.
3. Make sure a `GET` from `shuttle` to `http://probe.starfleet-086-040-cap:9898/` gets HTTP 200 and a `POST` from `shuttle` gets HTTP 403.
4. Make sure a request from `scout` gets HTTP 403 and the plain connection from `drifter` is reset.

Do not change the workloads.
