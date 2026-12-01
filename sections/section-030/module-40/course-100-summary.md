# Summary

A Gateway can handle TLS (Transport Layer Security) in three ways. With terminate, the Gateway ends TLS and sends plain HTTP to the backend. With re-encryption, the Gateway ends TLS, reads the request and opens a new TLS connection to the backend. With passthrough, the Gateway does not decrypt anything and sends the encrypted bytes to the backend that serves the SNI (Server Name Indication) name.

A BackendTLSPolicy turns on re-encryption for one Service port. `targetRefs` names the Service and, with `sectionName`, the port name. `validation.caCertificateRefs` points at a ConfigMap whose key `ca.crt` holds the CA (certificate authority) certificate. `validation.hostname` is the SNI name that the proxy sends, and the name that must appear in the backend certificate. The policy status lists each Gateway as an ancestor with `Accepted` and `ResolvedRefs` conditions. The Gateway can also present its own client certificate to backends with `spec.tls.backend.clientCertificateRef`.

A passthrough listener uses `protocol: TLS`, `tls.mode: Passthrough` and no `certificateRefs`. A TLSRoute attaches to it, and its required `hostnames` list holds the SNI names it serves. The proxy cannot see the HTTP request, so it cannot match paths, add filters or check client certificates. The client checks the certificate of the backend.

Mutual TLS (mTLS) makes the client prove who it is too. The Gateway field `spec.tls.frontend.default.validation.caCertificateRefs` names a ConfigMap with the CA that signs client certificates. The default mode `AllowValidOnly` rejects clients without a valid certificate. `AllowInsecureFallback` lets them in and sets the Gateway condition `InsecureFrontendValidationMode`. `spec.tls.frontend.perPort` overrides the default for one port. Client validation applies only to HTTPS listeners.

Key facts to remember:

- BackendTLSPolicy and frontend validation both read the CA from a ConfigMap with the key `ca.crt`.
- A BackendTLSPolicy needs exactly one of `caCertificateRefs` and `wellKnownCACertificates`.
- Without `sectionName`, a BackendTLSPolicy applies to every port of the Service.
- Passthrough needs `protocol: TLS` and a TLSRoute; an HTTPRoute cannot attach to it.
- In passthrough, the client sees the backend certificate.
- `AllowValidOnly` is the default validation mode; `AllowInsecureFallback` is for testing.

<!-- astrona:playground:destroy -->
