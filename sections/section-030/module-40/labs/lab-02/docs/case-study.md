---
exam_objectives:
- Managing TLS Certificates for Gateway API
---
# Starting Environment

Envoy Gateway v1.10.0 runs in `envoy-gateway-system`, and the GatewayClass `eg` gives every Gateway proxy a ClusterIP Service. The Gateway API CRDs that Envoy Gateway installs serve TLSRoute as `gateway.networking.k8s.io/v1`. The namespace `starfleet-086-030-04-02` runs the Deployment `probe` (podinfo) with plain HTTP on port 9898 and HTTPS on port 9899, using the Secret `probe-tls`, a certificate for `vault.example.test` from a lab CA. The Service `probe` names the ports `http` and `https`. The Gateway `bridge` has one listener `http` on port 80 for `bridge.example.test`, used by the HTTPRoute `bridge`. The ConfigMap `vault-ca` holds the lab CA certificate and is mounted in `shuttle` (curl) at `/etc/vault-ca/ca.crt`. No TLSRoute exists.
