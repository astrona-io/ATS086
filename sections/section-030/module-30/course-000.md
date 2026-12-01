# Redirects And Several Certificates

A real site rarely has only one listener. Users still type `http://` in the browser, so the Gateway must send them on to HTTPS. One Gateway often serves several host names, and each name needs its own certificate. When a client reports a certificate error, you must find out which certificate the Gateway really serves.

This module covers those three jobs. A listener is the part of a Gateway that accepts connections on one port with one protocol. You add a plain HTTP listener next to the HTTPS listener and answer every plain request with a redirect. You then serve two host names on one port and read the certificate that each name gets.

## What you will learn

After this module, you can:

- write a Gateway with an HTTP listener and an HTTPS listener;
- attach an HTTPRoute to one listener with `sectionName`;
- redirect HTTP requests to HTTPS with the `RequestRedirect` filter and choose a status code;
- serve several host names on one port, each with its own certificate;
- check the served certificate with `openssl s_client` and `curl`.

## How the module is laid out

You start with **Two Listeners And A Redirect**, which adds port 80 and sends every plain request to HTTPS. A lab follows it. **Redirect Options And Status Codes** explains the other fields of a redirect and when to use each status code. **Several Hostnames And Certificates** puts two sites on one port. **Checking The Served Certificate** shows how to read the certificate a client receives and how to match a symptom to its cause.

## Before you start

You should know how a Gateway listener terminates TLS (Transport Layer Security) with a certificate stored in a Secret of type `kubernetes.io/tls`. You should also be able to use `kubectl get`, `kubectl apply` and `kubectl exec`.

## Your playground

Your playground is a `kind` cluster that runs Kubernetes v1.37 with Envoy Gateway v1.10.0. Envoy Gateway is the controller that turns Gateway and route objects into configuration for an Envoy proxy. The cluster already runs these objects:

| Namespace | Object | What it is |
| --- | --- | --- |
| cluster | GatewayClass `eg` | Tells Envoy Gateway to manage Gateways of this class |
| `starfleet` | Deployment and Service `probe` | A small web server (podinfo) on port 9898 |
| `starfleet` | Pod `shuttle` | A client pod with `curl` |
| `starfleet` | Secrets `bridge-tls` and `scout-tls` | Self-signed certificates for `bridge.example.test` and `scout.example.test` |
| `starfleet` | Gateway `bridge` and HTTPRoute `bridge` | An HTTPS listener named `https` on port 443, and a route bound to it |

`kubectl` already points at the playground cluster. Start your playground now and keep it running while you read:

<!-- astrona:playground -->
