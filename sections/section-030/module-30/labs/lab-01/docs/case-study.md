---
exam_objectives:
- Managing TLS Certificates for Gateway API
---
# Starting Environment

Envoy Gateway v1.10.0 runs in `envoy-gateway-system`, and the GatewayClass `eg` gives every Gateway proxy a ClusterIP Service. The namespace `starfleet-086-030-03-01` runs the Deployment and Service `probe` (podinfo on port 9898), the client pod `shuttle` (curl) and the Secret `bridge-tls`, a certificate for `bridge.example.test` from a lab CA. The Gateway `bridge` has one listener, `https`, on port 443 that terminates TLS with `bridge-tls`. The HTTPRoute `bridge` attaches to that listener with `sectionName: https` and sends requests to `probe`. The ConfigMap `bridge-ca` holds the CA certificate and is mounted in `shuttle` at `/etc/bridge-ca/ca.crt`.
