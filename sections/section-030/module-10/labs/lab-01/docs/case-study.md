---
exam_objectives:
- Managing TLS Certificates for Gateway API
---
# Starting Environment

Envoy Gateway v1.10.0 runs in `envoy-gateway-system`. The GatewayClass `eg` points at the EnvoyProxy `edge-proxy`, which gives every Gateway proxy a Service of type ClusterIP, because the lab cluster has no load balancer. The namespace `starfleet-086-030-01-01` runs the Deployment and Service `probe` (podinfo on port 9898), the client pod `shuttle` (curl) and the Secret `bridge-tls` of type `kubernetes.io/tls`. A small lab certificate authority (CA) signed that certificate for `bridge.example.test`. The ConfigMap `bridge-ca` holds the CA certificate and is mounted in `shuttle` at `/etc/bridge-ca/ca.crt`. No Gateway or HTTPRoute exists.
