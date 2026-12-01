# Several Hostnames And Certificates

One Gateway can serve many sites. Each HTTPS listener can have its own host name and its own certificate, and the proxy must pick the right certificate before it sees any HTTP request. This page shows how the proxy picks the certificate and how to add a second site to the same port.

## SNI selects the certificate

TLS starts with a handshake, before the client sends the HTTP request. In the first message of the handshake, the client sends the host name it wants in a field called Server Name Indication (SNI). The Envoy proxy compares that name with the host names of the listeners on the port. It then sends the certificate of the matching listener.

A client that sends no SNI name, or a name that no listener matches, gets no matching certificate. The handshake then fails. This is why a check with an IP address alone, without a host name, often fails while a real client works.

## Two HTTPS listeners on one port

Two HTTPS listeners can share port 443 when their host names differ. The Gateway below keeps the `http` and `https` listeners and adds a listener named `https-scout` for `scout.example.test`. The playground already holds the Secret `scout-tls` with a certificate for that name.

Save this as `gateway-bridge-two-hosts.yaml`:

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: bridge
  namespace: starfleet
spec:
  gatewayClassName: eg
  listeners:
  - name: http
    protocol: HTTP
    port: 80
    hostname: bridge.example.test
    allowedRoutes:
      namespaces:
        from: Same
  - name: https
    protocol: HTTPS
    port: 443
    hostname: bridge.example.test
    tls:
      mode: Terminate
      certificateRefs:
      - kind: Secret
        name: bridge-tls
    allowedRoutes:
      namespaces:
        from: Same
  - name: https-scout
    protocol: HTTPS
    port: 443
    hostname: scout.example.test
    tls:
      mode: Terminate
      certificateRefs:
      - kind: Secret
        name: scout-tls
    allowedRoutes:
      namespaces:
        from: Same
```

Apply it:

```sh
kubectl apply -f gateway-bridge-two-hosts.yaml
```

Then check the result. The command prints one line per listener with the status of its `ResolvedRefs` condition, which tells you whether the listener found its Secret:

```sh
kubectl -n starfleet get gateway bridge -o jsonpath='{range .status.listeners[*]}{.name}{" "}{.conditions[?(@.type=="ResolvedRefs")].status}{"\n"}{end}'
```

Each listener must show `True`. If a Secret is missing from the namespace of the Gateway, that listener shows `False` with the reason `InvalidCertificateRef`, and the other listeners keep working.

![Diagram: the proxy picks the certificate by the SNI name the client sends](images/sni-certificate-selection.svg)

The diagram shows two clients on the same port. Each one sends a different SNI name and receives a different certificate.

## Wildcard host names

A listener host name may start with `*.` to cover every name one level below it, for example `*.example.test`. When an exact listener such as `bridge.example.test` and a wildcard listener share a port, the exact name wins for `bridge.example.test`, and the wildcard covers the other names. The certificate of a wildcard listener must also be valid for those names, so it needs the wildcard name in its subject alternative names (SANs). The SANs are the list of names a certificate is valid for.

## More than one certificate on a listener

The field `certificateRefs` is a list, so one listener may reference more than one Secret. The Gateway API requires support for one reference only; more than one is implementation-specific. A common reason for two references is one RSA and one ECDSA certificate for the same name. Do not use a list of certificates to serve several host names. Use one listener per host name instead, which works on every implementation.

You now know how the proxy picks a certificate by SNI and how to serve two sites on one port. The open question is how to prove which certificate a client really receives.

## Common pitfalls

> [!WARNING]
> - **Two listeners with the same port, protocol and host name.** The listeners conflict, and the Gateway reports the conflict in the listener conditions.
> - **A wildcard listener with a certificate for a single name.** Clients that ask for other names reject the certificate.
> - **Referencing a Secret in another namespace without permission.** The listener shows `ResolvedRefs: False` until a ReferenceGrant in the namespace of the Secret allows it.
> - **Testing with an IP address instead of a host name.** The client sends no SNI name and gets no matching certificate.
