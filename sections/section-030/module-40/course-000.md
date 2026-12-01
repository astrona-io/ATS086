# Backend TLS, Passthrough And Client Certificates

So far, TLS (Transport Layer Security) ended at the Gateway. The client checked the certificate of the Gateway, and the Gateway sent the request on to the backend in plain text. That is often not enough. A security rule may require encryption on every hop inside the cluster. A backend may need to keep its own private key. A service may accept only clients that prove who they are.

This module covers those three cases. You make the Gateway open a TLS connection to the backend and check the backend certificate. You pass the encrypted traffic through the Gateway untouched, so the backend ends TLS itself. Finally, you make the Gateway ask each client for a certificate and reject clients without a valid one.

## What you will learn

After this module, you can:

- explain where TLS starts and ends for terminate, re-encrypt and passthrough;
- check a backend certificate with a BackendTLSPolicy and a CA (certificate authority) stored in a ConfigMap;
- read the `Accepted` and `ResolvedRefs` conditions of a BackendTLSPolicy;
- write a `TLS` listener in `Passthrough` mode and a TLSRoute that routes by host name;
- require client certificates at the Gateway with `spec.tls.frontend`, and explain the two validation modes.

## How the module is laid out

You start with **Backend TLS With BackendTLSPolicy**, which encrypts the hop from the Gateway to the backend. A lab follows it. **TLS Passthrough With TLSRoute** lets the backend end TLS itself, and a lab follows it too. **Client Certificates At The Gateway** makes the Gateway check the certificate of each client, and the last lab follows it.

## Before you start

You should be able to write a Gateway with an HTTPS listener and an HTTPRoute, and find the proxy Service of a Gateway by its labels. You should also know what SNI (Server Name Indication) is: the field in which a TLS client sends the host name it wants.

## Your playground

Your playground is a `kind` cluster that runs Kubernetes v1.37 with Envoy Gateway v1.10.0. Two lab certificate authorities were created at start-up. `Starfleet Lab CA` signs the server certificates, and `Crew Lab CA` signs the client certificate of `shuttle`. The cluster already runs these objects:

| Namespace | Object | What it is |
| --- | --- | --- |
| cluster | GatewayClass `eg` | Tells Envoy Gateway to manage Gateways of this class |
| `starfleet` | Deployment and Service `probe` | podinfo with port `http` (9898) and port `https` (9899) |
| `starfleet` | Secret `probe-tls` | The backend certificate for `probe.internal.test` and `vault.example.test`, and the CA certificate in key `ca.crt` |
| `starfleet` | Secret `bridge-tls` | The certificate of the Gateway listener for `bridge.example.test` |
| `starfleet` | Secret `crew-ca` | The CA certificate that signs client certificates, in key `ca.crt` |
| `starfleet` | Pod `shuttle` | A client pod with `curl`; `/etc/shuttle` holds its client certificate, its key and the server CA |
| `starfleet` | Gateway `bridge` and HTTPRoute `bridge` | An HTTPS listener named `https` on port 443, and a route to `probe` port 9898 |

`kubectl` already points at the playground cluster. Start your playground now and keep it running while you read:

<!-- astrona:playground -->
