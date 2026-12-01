# Pass TLS Through To A Backend With TLSRoute

In namespace `starfleet-086-030-04-02`, the Service `probe` serves its own certificate for `vault.example.test` on port 9899. The team wants the proxy to forward the encrypted connection without decrypting it. The Gateway `bridge` has only the listener `http` today.

1. Add a listener `tls` to the Gateway `bridge`: protocol TLS, port 443, host name `vault.example.test`, TLS mode `Passthrough`, routes from the same namespace only. Keep the listener `http`.
2. Create a TLSRoute `vault` that attaches only to the listener `tls`, matches `vault.example.test` and sends traffic to `probe` on port 9899. The route must be accepted with resolved references.
3. The pod `shuttle` must get HTTP 200 from `https://vault.example.test/healthz` through the proxy Service, trusting the certificate with `/etc/vault-ca/ca.crt`.

Do not change the HTTPRoute `bridge`, the Secret or the workloads.
