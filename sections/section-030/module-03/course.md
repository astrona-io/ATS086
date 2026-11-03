---
draft: true
exam_objectives:
- Managing TLS Certificates for Gateway API
---
# HTTPS Redirects, Several Hostnames And Certificate Checks

A real site rarely has one listener. Users type `http://`, and the Gateway must send them to HTTPS. One Gateway often serves several host names, and each name needs its own certificate. This module teaches how to add a plain HTTP listener that redirects to HTTPS, how listeners choose a certificate by host name, and how to check which certificate a Gateway serves.

## Learning objectives

After this module you can:

- Write a Gateway with an HTTP listener and an HTTPS listener.
- Attach an HTTPRoute to one listener with `sectionName`.
- Redirect HTTP requests to HTTPS with the `RequestRedirect` filter.
- Serve several host names, each with its own certificate.
- Check the served certificate with `openssl s_client` and `curl`.

## Before you start

You need to know how a Gateway listener terminates TLS. The playground is the two-node kind cluster with Envoy Gateway v1.9.3 and a Gateway that already serves HTTPS:

| Namespace | Object | What it is |
| --- | --- | --- |
| `starfleet` | Deployment `probe` and Service `probe` | A small HTTP server on port 9898 |
| `starfleet` | Pod `shuttle` | A client pod with `curl` |
| `starfleet` | Secrets `bridge-tls` and `scout-tls` | Self-signed certificates for `bridge.example.test` and `scout.example.test` |
| `starfleet` | Gateway `bridge` and HTTPRoute `bridge` | An HTTPS listener on port 443 |

Launch the playground:

<!-- astrona:playground -->

Check that the Gateway is programmed.

```sh
kubectl -n starfleet get gateway bridge
```

## How the module is organised

The first part adds the HTTP listener and the redirect, and a graded lab follows it. The second part covers redirect options. The third part covers several host names and certificates. The fourth part checks the served certificate. A summary closes the module.

## Words used in this module

- **Listener** is a port and protocol on a Gateway that accepts connections.
- **SNI** (Server Name Indication) is the host name that a client sends in the TLS handshake, so the server can choose the right certificate.
- **Redirect** is a response with status 301 or 302 that tells the client to request another address.

## Common pitfalls

> [!WARNING]
> - Attaching the redirect route to every listener. It then redirects HTTPS requests as well.
> - Forgetting that the redirect needs a listener on port 80.
> - Testing by name when the name does not resolve. Use `--resolve` with the address of the proxy Service.
