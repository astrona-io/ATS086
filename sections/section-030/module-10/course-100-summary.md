# Summary

A Gateway is the place in the cluster that holds a certificate and ends the TLS session for HTTPS traffic. You described a listener, attached a route, sent a test request and read the status that the controller writes.

A GatewayClass names the controller. A Gateway lists listeners, and an HTTPRoute attaches to a listener through `parentRefs`. An HTTPS listener in `Terminate` mode presents the certificate from a Secret, decrypts the request and sends plain HTTP to the backend. In `Passthrough` mode, the proxy forwards the encrypted stream, and the backend holds the certificate.

To test a listener, find the proxy Service by its labels in `envoy-gateway-system` and send a request from a pod with `curl --resolve`, so that the host name stays in the URL. When something fails, read the status in a fixed order: the Gateway, then the listener, then the route. The reason on each condition names the fault.

`allowedRoutes` decides which namespaces and route kinds may attach to a listener. Every route that attaches is served with the certificate of the listener, so keep the rule as narrow as the job allows.

Key facts to remember:

- The certificate Secret has type `kubernetes.io/tls` with the keys `tls.crt` and `tls.key`, and the certificate names the host in its SAN list.
- A Secret in another namespace needs a ReferenceGrant in the namespace of the Secret.
- `ResolvedRefs` `False` with `InvalidCertificateRef` means a missing or broken Secret. `RefNotPermitted` means a missing grant.
- `NoMatchingListenerHostname` on a route means its host names do not overlap with the listener.
- A route attaches only if the namespace is allowed and the host names overlap. `attachedRoutes` counts the routes that did.
- In a cluster without a load balancer, a `ClusterIP` proxy Service lets the Gateway become `Programmed`.
- BackendTLSPolicy adds a second TLS session from the proxy to the backend.

<!-- astrona:playground:destroy -->
