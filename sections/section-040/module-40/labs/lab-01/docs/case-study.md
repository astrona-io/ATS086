---
exam_objectives:
- Implementing Pod-level Authentication and Authorization
---
# Starting Environment

The cluster runs Istio 1.31.4 in sidecar mode. The namespace `starfleet-086-040-04-01` is injected and runs the Deployment and Service `probe`, a podinfo web server on TCP port 9898 with the pod label `app: probe`, and the client pods `shuttle` and `scout`, each with a sidecar and a container named `client` with `curl`. During setup, a script created an RSA key pair, published the public key as a JSON Web Key Set in the ConfigMap `jwt-demo` (key `jwks`), and signed a token with the private key (key `token`). The token has the issuer `testing@starfleet.example`, the subject `shuttle-user` and the key id `starfleet-demo`, and it stays valid for 30 days. No RequestAuthentication or AuthorizationPolicy exists.
