# Summary

cert-manager keeps certificates valid, so nobody has to copy and replace them by hand. In a cluster that uses the Gateway API, it issues the certificates that the listeners of a Gateway read from Secrets.

An Issuer works in one namespace, and a ClusterIssuer works in all namespaces. The spec of an issuer sets its type, such as self-signed, CA or ACME. A Certificate makes cert-manager create a CertificateRequest, and for ACME also an Order and Challenges. The signed certificate and the key land in the Secret named by the Certificate, and the condition `Ready` turns `True`.

With `gatewayAPI.enabled` set in the controller configuration, an annotation on a Gateway makes cert-manager create the Certificate for each HTTPS listener that has a host name and a Secret name. The older field `enableGatewayAPI` is deprecated in cert-manager v1.21 but still works. The annotation `cert-manager.io/cluster-issuer` names a ClusterIssuer, and `cert-manager.io/issuer` names an Issuer.

A Gateway may use a Secret in another namespace only when a ReferenceGrant in the namespace of the Secret allows it. Certificates renew at their renewal time into the same Secret, and the proxy loads the new certificate without a restart. To find a fault, read the conditions in order: Gateway, Certificate, CertificateRequest, issuer.

ACME issuers prove control of a name with an HTTP-01 or DNS-01 challenge before they sign. A Certificate also sets the lifetime, the renewal time and the private key.

Key facts to remember:

- The Gateway API CRDs must exist before cert-manager starts.
- The annotation needs a host name, `tls.mode: Terminate` and a `certificateRefs` entry on the listener. The Certificate takes the name of the Secret.
- The ReferenceGrant belongs in the namespace of the Secret, and `RefNotPermitted` means it is missing.
- The Secret name stays the same after renewal.
- Clients must trust the CA of the issuer.
- HTTP-01 through a Gateway needs an HTTP listener on port 80. Only DNS-01 gives wildcard certificates.
- `renewBefore` must stay well below `duration`, and `rotationPolicy` defaults to `Always`.

<!-- astrona:playground:destroy -->
