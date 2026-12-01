# Use A Certificate From Another Namespace

The security team keeps TLS keys in namespace `vault-086-030-02-02`. Publish the Service `probe` in `starfleet-086-030-02-02` over HTTPS at `bridge.example.test`, with a certificate that cert-manager issues and stores in `vault-086-030-02-02`. The HTTPRoute `bridge` already waits for a Gateway named `bridge`.

1. Create a Certificate `bridge-cert` in `vault-086-030-02-02` for `bridge.example.test` from the ClusterIssuer `starfleet-ca`, stored in the Secret `bridge-tls`. It must be ready.
2. Allow Gateways in `starfleet-086-030-02-02` to refer to the Secret `bridge-tls` in `vault-086-030-02-02`.
3. Create a Gateway `bridge` in `starfleet-086-030-02-02` with the class `eg` and one listener `https`: protocol HTTPS, port 443, host name `bridge.example.test`, TLS mode `Terminate` with the Secret `bridge-tls` from `vault-086-030-02-02`, routes from the same namespace only. The listener must be programmed with every reference resolved.
4. The pod `shuttle` must get HTTP 200 from `https://bridge.example.test/healthz` through the proxy Service and trust the certificate with `/etc/starfleet-ca/ca.crt`.

Do not copy the Secret into `starfleet-086-030-02-02`, and do not change the HTTPRoute, the issuers or the workloads.
