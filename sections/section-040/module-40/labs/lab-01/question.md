# Require A Valid JWT On A Workload

Istio runs in sidecar mode. The namespace `starfleet-086-040-04-01` is injected and runs the Service `probe` (pod label `app: probe`, port 9898) and the client pod `shuttle`. The ConfigMap `jwt-demo` holds a key set under the key `jwks` and a signed token under the key `token`. The token has the issuer `testing@starfleet.example` and the subject `shuttle-user`.

1. Create a RequestAuthentication named `probe-jwt` in `starfleet-086-040-04-01` for the pods labelled `app: probe`. It trusts the issuer `testing@starfleet.example` with the key set from the ConfigMap, given inline in the field `jwks`. A request with an invalid token then gets HTTP 401.
2. Create an AuthorizationPolicy named `probe-require-jwt` with the action `ALLOW` for the same pods. It allows only the request principal `testing@starfleet.example/shuttle-user`.
3. Make sure a request from `shuttle` to `http://probe.starfleet-086-040-04-01:9898/` with the header `Authorization: Bearer <token>` gets HTTP 200.
4. Make sure the same request without a token gets HTTP 403.

Do not change the ConfigMap or the workloads.
