---
draft: true
exam_objectives:
- Managing TLS Certificates for Gateway API
---
# Issuing Gateway Certificates With cert-manager

A certificate in a Secret works until it expires. Creating certificates by hand, copying them into Secrets and replacing them before the expiry date does not scale and is easy to forget. cert-manager is a controller that automates the work: it requests certificates from an issuer, stores them in Secrets and renews them before they expire.

This module explains how cert-manager works with the Gateway API. It covers the resources that describe an issuer and a certificate, the annotation that makes cert-manager create certificates for the listeners of a Gateway and the grant that lets a Gateway use a Secret from another namespace. It also covers how to follow a failed request through the chain of objects.

The module has four parts. The first part explains issuers, certificates and the Gateway annotation. The second part explains cross-namespace references, renewal and troubleshooting. A graded lab follows the second part. The third part covers ACME and Let's Encrypt with Gateway API, and the fourth part covers certificate properties and renewal tuning. The summary closes the module.

## Learning objectives

After this module you can:

- Explain the difference between an Issuer and a ClusterIssuer.
- Describe the chain from Certificate to CertificateRequest to Secret.
- Enable the Gateway API support of cert-manager.
- Annotate a Gateway so that cert-manager issues a certificate for each HTTPS listener.
- State the rules that a listener must meet for the annotation to work.
- Write a Certificate by hand and a ReferenceGrant that lets a Gateway use its Secret.
- Read the conditions of each object in the chain to find a fault.
- Explain when and how a certificate is renewed.

## Before you start

You need to know how a Gateway terminates TLS with a certificate Secret, and what a namespace boundary means for a Secret.

Your playground is a kind cluster with Envoy Gateway v1.9.3 and cert-manager v1.21.3. cert-manager runs with its Gateway API support switched on. The cluster has an issuer that signs with a private certificate authority (CA), created for this course:

| Namespace | Object | What it is |
| --- | --- | --- |
| cluster | GatewayClass `eg` | Managed by Envoy Gateway |
| cluster | ClusterIssuer `starfleet-ca` | Signs certificates with a private CA |
| `starfleet` | Deployment `probe` and Service `probe` | A small HTTP server on port 9898 |
| `starfleet` | Pod `shuttle` | A client pod with `curl` |

Launch the playground:

<!-- astrona:playground -->

Check the starting state:

```sh
kubectl get clusterissuer starfleet-ca
kubectl -n cert-manager get pods
kubectl -n starfleet get gateway,certificate,secret
```

The issuer shows `True` in its ready column. The cert-manager pods run. No Gateway, Certificate or certificate Secret exists in `starfleet`.

## Terms used in this module

- **cert-manager** is a Kubernetes controller that issues and renews certificates.
- **Issuer and ClusterIssuer** describe a source of certificates. An Issuer works in one namespace, and a ClusterIssuer works in all namespaces.
- **Certificate** is a request for a certificate that cert-manager keeps valid.
- **CertificateRequest** is one signing request that cert-manager creates for a Certificate.
- **ReferenceGrant** is a Gateway API object that permits references from one namespace to objects in its own namespace.
- **Renewal** is the issue of a new certificate before the old one expires.

## What you will have built at the end

A Gateway with the issuer annotation causes cert-manager to issue a certificate for the host name of the listener. The certificate lands in the Secret that the listener references, and a request from `shuttle` returns `200`. The certificate is signed by the private CA, and the issuer name is visible in the handshake.

## How to work with the playground

The playground is a disposable cluster. Nothing you do in it affects another environment, and it is removed when you finish the module. This means you can make mistakes on purpose and learn from the result.

Work in this order:

1. Read the module text first, so that the terms are known before you type a command.
2. Connect `kubectl` to the playground cluster with the kubeconfig that Astrona prints for it.
3. Check the starting state before you change anything. Write down what you see, so that you can compare it later.
4. Make one change at a time. After each change, run the command that shows its effect.
5. Save every configuration to a file first, then apply the file. A saved file can be read again, changed and applied again.
6. When something does not work, read the object with `kubectl describe` and the events at the end of its output before you guess.

The playground has no task and no grading. A graded lab follows the module and uses a separate environment. In the lab, a validation script checks the result with the same kind of commands that you use here.

## Why the order matters

Network and security settings often fail silently. A policy that has a typo in a label still applies, and it selects nothing. A tunnel that is configured but blocked by a firewall still shows a correct configuration. For this reason, each part ends with a check that shows the effect of the change and not only the setting. Get used to proving the effect with a request, a status line or a log line, because a configuration file alone proves nothing.

## Common pitfalls

- Starting cert-manager without the Gateway API support and expecting the annotation to work.
- Using an Issuer in another namespace than the Gateway.
- Forgetting the hostname on the listener. The annotation needs it.
- Treating a Certificate that is not ready as a Gateway problem. The Gateway only waits for the Secret.
