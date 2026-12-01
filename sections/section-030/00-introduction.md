# Managing TLS Certificates for Gateway API

Traffic that enters a cluster often carries passwords, tokens and personal data. TLS (Transport Layer Security) encrypts that traffic and proves to the client that it talks to the right server. The proof is a certificate: a signed file that ties a public key to one or more host names.

The Gateway API is the Kubernetes API for traffic that enters a cluster. A Gateway listens on ports, and routes send the requests on to Services. In this section, you decide where TLS starts and ends on that path. The Gateway can end TLS with its own certificate, pass encrypted traffic through to the backend, open a new TLS connection to the backend, or ask the client for a certificate of its own.

Certificates also expire. A certificate that nobody renews breaks a site on a known date. You learn to let cert-manager issue and renew Gateway certificates, and to check which certificate a client really receives. The examples use Envoy Gateway as the Gateway API implementation.

## What you will learn

The section moves from one HTTPS listener to TLS on every hop:

- **Terminate TLS On A Gateway.** How GatewayClass, Gateway and routes fit together, how an HTTPS listener ends TLS with a certificate Secret, and how to read listener conditions to find a fault.
- **Issue Gateway Certificates With cert-manager.** Let cert-manager create and renew the certificate Secret from an annotation on the Gateway, and use a ReferenceGrant to share a Secret across namespaces.
- **Redirects And Several Certificates.** Send plain HTTP requests to HTTPS, serve several host names on one port with one certificate each, and read the certificate a client receives.
- **Backend TLS, Passthrough And Client Certificates.** Check the certificate of a backend with BackendTLSPolicy, pass TLS through to a backend with TLSRoute, and require a client certificate at the Gateway.

## How this section works

Each module has its own playground: a private `kind` cluster that runs Kubernetes v1.37 with Envoy Gateway. Start it from the first page of the module and keep it running while you read, because every page has commands to try.

When a page teaches a skill you can be graded on, a lab comes right after it. A lab gives you a short task in a fresh cluster and checks your result. Each module ends with a summary and a short knowledge check. The section ends with a capstone lab that combines the skills.

## By the end of this section

You will be able to:

- write an HTTPS listener that terminates TLS with a certificate Secret, and read its conditions;
- let cert-manager issue the certificate for a Gateway listener, and allow a Secret in another namespace with a ReferenceGrant;
- redirect HTTP to HTTPS and serve several host names, each with its own certificate;
- check the served certificate with `openssl` and `curl`;
- make the Gateway check the certificate of a backend with BackendTLSPolicy;
- pass TLS through the Gateway to a backend with a TLSRoute;
- require a valid client certificate at the Gateway.
