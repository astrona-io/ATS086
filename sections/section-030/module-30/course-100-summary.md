# Summary

A Gateway often needs a plain HTTP listener next to its HTTPS listener. Each listener has a name, and an HTTPRoute attaches to one listener when its `parentRefs` entry sets `sectionName`. A route on the HTTP listener with the `RequestRedirect` filter answers each plain request with a redirect to HTTPS. The proxy answers the request itself, so the route needs no backend. A field that the redirect does not set keeps the value of the original request.

The status code decides how long clients remember a redirect. `301` is permanent, and browsers and caches store it. `302` is temporary, so use it while you test. A route attaches to a listener only when their host names match. Otherwise its `Accepted` condition shows the reason `NoMatchingListenerHostname`.

One port can serve several host names. The client sends the name it wants in the SNI (Server Name Indication) field of the TLS handshake, and the proxy sends the certificate of the listener with that host name. An exact host name wins over a wildcard. Use one listener per host name, because support for more than one `certificateRefs` entry is implementation-specific.

To see what a client receives, forward a local port to the proxy Service and read the certificate with `openssl s_client -servername`. `curl` reports the result of the certificate check in `ssl_verify_result`, where `0` means the certificate verified.

Key facts to remember:

- `sectionName` binds a route to one listener by the listener name.
- `RequestRedirect` with `scheme: https` and no `port` sends the client to port 443.
- `301` is permanent and `302` is temporary; `302` is the default.
- The SNI name picks the listener and its certificate.
- Each listener reports `ResolvedRefs` for its certificate Secret.
- `openssl s_client -servername <name>` shows the subject, issuer, dates and SANs of the served certificate.

<!-- astrona:playground:destroy -->
