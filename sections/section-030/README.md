---
draft: true
exam_objectives:
- Managing TLS Certificates for Gateway API
---
# Managing TLS Certificates for Gateway API

This section covers TLS for the Gateway API. It explains how a listener terminates TLS with a certificate Secret, how to test and troubleshoot a listener, how cert-manager issues and renews certificates for Gateways and how a ReferenceGrant lets a Gateway use a Secret from another namespace. The exercises use Envoy Gateway and cert-manager in a kind cluster.

Each module has a landing page, several reading parts and a summary. The readings use a private playground for hands-on steps. Each module has one graded lab, and the section ends with a capstone lab and a knowledge check.

## Modules

**Terminating TLS On A Gateway**

- Name the roles of GatewayClass, Gateway and route.
- Write an HTTPS listener with certificateRefs.
- Tell terminate from passthrough.
- Read listener conditions to find a fault.

**Issuing Gateway Certificates With cert-manager**

- Tell Issuer from ClusterIssuer.
- Describe the issuing chain.
- Use the Gateway annotation and its rules.
- Write a ReferenceGrant and read renewal dates.

**HTTPS Redirects, Several Hostnames And Certificate Checks**

- Add an HTTP listener and an HTTPRoute redirect.
- Choose a redirect status code.
- Serve several hostnames with several certificates.
- Check the certificate that a listener serves.

## Labs and quiz

The labs are marked UNTESTED: they passed static checks and have not been run. The capstone lab combines the skills of the section. The quiz has single-choice questions and a pass score of 70 percent.
