---
exam_objectives:
- Managing TLS Certificates for Gateway API
---
# Starting Environment

Envoy Gateway v1.10.0 runs in `envoy-gateway-system`, and the GatewayClass `eg` gives every Gateway proxy a ClusterIP Service. The namespace `starfleet-086-030-04-01` runs the Deployment `probe` (podinfo) with plain HTTP on port 9898 and HTTPS on port 9899. Its certificate comes from the Secret `probe-tls` (type `kubernetes.io/tls`, keys `tls.crt`, `tls.key` and `ca.crt`), which a private lab CA signed for `probe.internal.test`. The Service `probe` names the ports `http` (9898) and `https` (9899). The Gateway `bridge` has one listener `http` on port 80 for `bridge.example.test`, and the HTTPRoute `bridge` sends that host to `probe` on port 9898. The pod `shuttle` (curl) is the client. No BackendTLSPolicy or ConfigMap `probe-ca` exists.
