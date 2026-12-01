# Validate A Backend Certificate With BackendTLSPolicy

In namespace `starfleet-086-030-04-01`, the Gateway `bridge` serves `http://bridge.example.test` through the HTTPRoute `bridge`, which sends plain HTTP to `probe` on port 9898. The Service `probe` also has the port `https` (9899), which serves a certificate for `probe.internal.test`. The Secret `probe-tls` holds that certificate and, in the key `ca.crt`, the CA that signed it. Make the proxy talk TLS to the backend and check its certificate.

1. Create a ConfigMap `probe-ca` with the CA certificate from the Secret `probe-tls` in the key `ca.crt`.
2. Create a BackendTLSPolicy `probe-tls` for the port `https` of the Service `probe`. It must trust only the ConfigMap `probe-ca` and check the host name `probe.internal.test`. The policy must be accepted.
3. Change the HTTPRoute `bridge` to send traffic only to `probe` on port 9899.
4. The pod `shuttle` must get HTTP 200 from `http://bridge.example.test/healthz` through the proxy Service.

Do not change the Gateway, the Secret or the workloads.
