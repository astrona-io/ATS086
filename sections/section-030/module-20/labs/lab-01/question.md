# Issue A Gateway Certificate With cert-manager

In namespace `starfleet-086-030-02-01`, publish the Service `probe` over HTTPS at `bridge.example.test` with a certificate that cert-manager issues from the ClusterIssuer `starfleet-ca`. The HTTPRoute `bridge` already waits for a Gateway named `bridge`.

1. Create a Gateway `bridge` with the class `eg` and one listener `https`: protocol HTTPS, port 443, host name `bridge.example.test`, TLS mode `Terminate`, Secret name `bridge-tls`, routes from the same namespace only. Annotate the Gateway so that cert-manager issues the certificate from the ClusterIssuer `starfleet-ca`.
2. cert-manager must create the Certificate `bridge-tls` from the Gateway, and it must be ready.
3. The Secret `bridge-tls` must have the type `kubernetes.io/tls` and come from `starfleet-ca`.
4. The pod `shuttle` must get HTTP 200 from `https://bridge.example.test/healthz` through the proxy Service and trust the certificate with `/etc/starfleet-ca/ca.crt`.

Do not create the Certificate or the Secret yourself, and do not change the HTTPRoute, the issuers or the workloads.
