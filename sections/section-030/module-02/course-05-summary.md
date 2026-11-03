---
draft: true
exam_objectives:
- Managing TLS Certificates for Gateway API
---
# Summary

cert-manager keeps certificates valid so that nobody has to copy and replace them by hand. In a Gateway API cluster, it issues the certificates that the listeners reference.

## What you learned

An Issuer works in one namespace, and a ClusterIssuer works in all namespaces. The type of an issuer is set in its spec: self-signed, CA, ACME and others. A Certificate leads cert-manager to create a CertificateRequest, and for ACME also an Order and Challenges. The signed certificate and the key land in the Secret named by the Certificate, and the condition `Ready` turns true.

With `enableGatewayAPI` set in the controller configuration, an annotation on a Gateway makes cert-manager create the Certificate for each HTTPS listener that has a hostname and a Secret name. The annotation `cert-manager.io/cluster-issuer` names a ClusterIssuer, and `cert-manager.io/issuer` names an Issuer.

A Gateway may refer to a Secret in another namespace only when a ReferenceGrant in the namespace of the Secret allows it. The grant names the referring kind and namespace and the target kind. Certificates renew at the renewal time into the same Secret, and the proxy loads the new certificate without a restart. To find a fault, read the conditions in order: Gateway, Certificate, CertificateRequest, issuer.

- The annotation needs a hostname on the listener.
- The ReferenceGrant belongs in the Secret namespace.
- The Secret name stays the same after renewal.
- Clients must trust the CA of the issuer.

ACME issuers prove control of a name with an HTTP-01 or DNS-01 challenge before they issue a certificate. A Certificate also sets the lifetime, the renewal time and the key algorithm, and `renewBefore` must stay well below `duration`.

<!-- astrona:playground:destroy -->
