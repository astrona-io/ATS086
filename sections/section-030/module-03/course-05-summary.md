---
draft: true
exam_objectives:
- Managing TLS Certificates for Gateway API
---
# Summary

A Gateway holds one or more listeners. Each listener has a port, a protocol and an optional host name. A plain HTTP listener on port 80 and an HTTPS listener on port 443 together let users who type `http://` arrive at the secure site.

An HTTPRoute attaches to a Gateway through `parentRefs`, and `sectionName` limits it to one listener. A route with a `RequestRedirect` filter answers by itself, with status 301 or 302, and needs no backend. The redirect route belongs to the HTTP listener only. Fields that the redirect leaves out keep the value of the request.

Several HTTPS listeners can share a port if their host names differ. During the TLS handshake the client sends the host name in the SNI field, and the proxy uses the certificate of the matching listener. Exact names win over wildcards, and one listener per host name is the portable design.

To check a Gateway, read the certificate that it serves for a given SNI name. Compare its alternative names and dates with the site, and read the listener conditions for reference problems.

- `sectionName` binds a route to one listener.
- 301 is permanent and cached, 302 is temporary.
- SNI selects the certificate.
- `openssl s_client -servername` shows the served certificate.

<!-- astrona:playground:destroy -->
