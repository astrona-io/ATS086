---
exam_objectives:
- Managing TLS Certificates for Gateway API
---
# Starting Environment

Envoy Gateway v1.10.0 runs in `envoy-gateway-system`, and the GatewayClass `eg` gives every Gateway proxy a ClusterIP Service. The Gateway API CRDs it installs (v1.6.1) include the Gateway field `spec.tls.frontend` for client certificate validation. The namespace `starfleet-086-030-04-03` runs the Deployment and Service `probe` (podinfo on port 9898) and the client pod `shuttle` (curl). The Gateway `bridge` has one listener `https` on port 443 for `bridge.example.test` that terminates TLS with the Secret `bridge-tls`, and the HTTPRoute `bridge` sends that host to `probe`. A second lab CA signed the client certificate in the Secret `shuttle-client`, mounted in `shuttle` at `/etc/shuttle-client`. The ConfigMap `client-ca` holds that CA certificate. The ConfigMap `bridge-ca`, mounted at `/etc/bridge-ca`, holds the CA of the server certificate.
