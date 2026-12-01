# Issue Gateway Certificates With cert-manager

A certificate in a Secret works until it expires. Creating certificates by hand, copying them into Secrets and replacing them before they expire takes time, and it is easy to forget. When a certificate expires, clients refuse to connect.

cert-manager is a Kubernetes controller that does this work for you. It asks an issuer for a certificate, stores the certificate in a Secret and renews it before it expires. It also works with the Gateway API. One annotation on a Gateway is enough to make cert-manager create a certificate for each HTTPS listener.

This module shows how cert-manager and the Gateway API work together. You learn the objects that describe an issuer and a certificate, the Gateway annotation, and the grant that lets a Gateway use a Secret from another namespace. You also learn how to follow a failed request through the chain of objects, how public certificates are issued with ACME, and how to tune the lifetime and the key of a certificate.

## What you will learn

After this module, you can:

- explain the difference between an Issuer and a ClusterIssuer;
- describe the chain from Certificate to CertificateRequest to Secret;
- switch on the Gateway API support of cert-manager;
- annotate a Gateway so that cert-manager issues a certificate for each HTTPS listener, and state the rules a listener must meet;
- write a Certificate by hand and a ReferenceGrant that lets a Gateway use its Secret;
- read the conditions of each object in the chain to find a fault;
- explain how an ACME issuer proves control of a domain through a Gateway;
- set the lifetime, the renewal time and the private key settings of a certificate.

## How the module is laid out

You start with **Issuers, Certificates And The Gateway Annotation**, which explains the objects of cert-manager and lets it issue a certificate for a listener. **Cross-Namespace References, Renewal And Troubleshooting** then keeps the certificate in a separate namespace, explains renewal and walks the chain of objects to find a fault. **ACME And Let's Encrypt With Gateway API** shows how a public certificate authority checks that you control a domain. **Certificate Properties And Renewal Tuning** closes the module with the fields that set the lifetime and the key of a certificate.

Two graded labs let you practise from a clean start: one issues a Gateway certificate with cert-manager, and one uses a certificate from another namespace through a ReferenceGrant.

## Before you start

You should know how a Gateway terminates TLS (Transport Layer Security) with a certificate from a Secret. You should also know that a Secret belongs to one namespace, and that a Gateway reads it from its own namespace by default.

## Your playground

Your playground is a `kind` cluster that runs Kubernetes v1.37 with Envoy Gateway v1.10.0 and cert-manager v1.22.0-alpha.0. cert-manager runs with its Gateway API support switched on. The cluster has an issuer that signs with a private CA (certificate authority), made for this course. The cluster already holds these objects:

| Namespace | Object | What it is |
| --- | --- | --- |
| cluster | GatewayClass `eg` | The class that Envoy Gateway manages |
| cluster | ClusterIssuer `starfleet-ca` | Signs certificates with a private CA |
| `starfleet` | Deployment `probe` and Service `probe` | A small HTTP server on port 9898 |
| `starfleet` | Pod `shuttle` | A client pod with `curl` |

No Gateway, no Certificate and no certificate Secret exist in `starfleet` yet. You create them while you read.

`kubectl` already points at the playground cluster. Start your playground now and keep it running while you read:

<!-- astrona:playground -->
