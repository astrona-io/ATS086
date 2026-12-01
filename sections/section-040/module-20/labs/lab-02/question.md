# Deny Writes And Guard A Path

Istio runs in sidecar mode, and the namespace `starfleet-086-040-02-02` requires strict mutual TLS. The Service `probe` (pod label `app: probe`) serves the paths `/`, `/version`, `/env` and `/headers` on port 9898. The mesh clients `shuttle` and `scout` run in the same namespace. The path `/env` shows the environment of the server, so only callers that send the header `x-crew: bridge` may read it.

1. Create an AuthorizationPolicy named `probe-deny-writes` with the action `DENY` for the pods labelled `app: probe`. It denies the methods `POST` and `DELETE`, so a `POST` or `DELETE` from `shuttle` to `http://probe.starfleet-086-040-02-02:9898/` gets HTTP 403.
2. Create an AuthorizationPolicy named `probe-allow-reads` with the action `ALLOW` for the same pods. Every rule allows only callers from the namespace `starfleet-086-040-02-02` and only the method `GET`. One rule allows the paths `/` and `/version`, so `shuttle` and `scout` get HTTP 200 there.
3. Add a second rule to `probe-allow-reads` that allows `GET /env` only when the request header `x-crew` has the value `bridge`. Without that header, `/env` returns HTTP 403.
4. Make sure every other path, for example `/headers`, returns HTTP 403, with or without the header.

Do not change the PeerAuthentication or the workloads.
