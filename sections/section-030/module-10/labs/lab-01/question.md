# Terminate TLS On A Gateway

In namespace `starfleet-086-030-01-01`, publish the Service `probe` (port 9898) over HTTPS at `bridge.example.test`. The Secret `bridge-tls` holds the certificate and key for that name, and the GatewayClass `eg` belongs to Envoy Gateway.

1. Create a Gateway `bridge` with the class `eg` and one listener `https`: protocol HTTPS, port 443, host name `bridge.example.test`, TLS mode `Terminate` with the Secret `bridge-tls`, routes from the same namespace only.
2. The Gateway and its listener must be programmed, with every certificate reference resolved.
3. Create an HTTPRoute `bridge` that attaches to the Gateway, matches `bridge.example.test` and sends requests to `probe` on port 9898. The route must be accepted.
4. The pod `shuttle` must get HTTP 200 from `https://bridge.example.test/healthz` through the proxy Service and trust the certificate with `/etc/bridge-ca/ca.crt`.

Do not change the Secret, the ConfigMap `bridge-ca` or the workloads.
