# Allow One Workload Identity

Istio runs in sidecar mode, and the namespace `starfleet-086-040-02-01` already requires strict mutual TLS. The Service `probe` runs there with the pod label `app: probe`. The client pods `shuttle` and `scout` use the service accounts `shuttle` and `scout`. Today both pods can call `probe`. Only `shuttle` may call it.

1. Create an AuthorizationPolicy named `probe-allow-shuttle` in `starfleet-086-040-02-01` for the pods labelled `app: probe`. It uses the action `ALLOW` and names only the principal of the service account `shuttle` in `starfleet-086-040-02-01`.
2. Make sure `shuttle` gets HTTP 200 from `http://probe.starfleet-086-040-02-01:9898/`.
3. Make sure `scout` gets HTTP 403 from the same URL.

Do not remove the PeerAuthentication `default`. Do not change the workloads.
