---
exam_objectives:
- Managing TLS Certificates for Gateway API
---
# Starting Environment

Envoy Gateway v1.10.0 runs in `envoy-gateway-system`, and the GatewayClass `eg` gives every Gateway proxy a ClusterIP Service. cert-manager v1.22.0-alpha.0 runs in `cert-manager` with its Gateway API support switched on (`gatewayAPI.enabled: true` in its ControllerConfiguration). The ClusterIssuer `starfleet-ca` signs certificates with a CA whose key is in the Secret `starfleet-ca` in `cert-manager`. The namespace `starfleet-086-030-02-01` runs the Deployment and Service `probe` (podinfo on port 9898), the client pod `shuttle` (curl) and the HTTPRoute `bridge`, which attaches to a Gateway named `bridge` and sends `bridge.example.test` to `probe`. The ConfigMap `starfleet-ca` holds the CA certificate and is mounted in `shuttle` at `/etc/starfleet-ca/ca.crt`. No Gateway, Certificate or Secret `bridge-tls` exists.
