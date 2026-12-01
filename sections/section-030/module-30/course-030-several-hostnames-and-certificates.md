---
draft: true
exam_objectives:
- Managing TLS Certificates for Gateway API
---
# Several Hostnames And Certificates

One Gateway can serve many sites. Each listener can have its own host name and its own certificate, and the proxy chooses the certificate from the name that the client sends in the TLS handshake. This part shows how to configure two names and what the rules of selection are.

## SNI selects the certificate

During the TLS handshake, the client sends the host name that it wants in a field called Server Name Indication (SNI). The proxy compares that name with the listeners on the port and uses the certificate of the matching listener. A client that sends no name, or a name that no listener matches, gets an error or the default certificate behaviour of the proxy.

## Two listeners on one port

Two HTTPS listeners can share port 443 if their host names differ. The Gateway below keeps the `http` listener and the `https` listener, and adds a second HTTPS listener. Save this as `gateway-bridge-two-hosts.yaml`:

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

<!-- astrona:playground:renew -->

The playground already holds the Secret `scout-tls` for `scout.example.test`. If a Secret is missing from the namespace of the Gateway, the listener reports `ResolvedRefs: False`. The `http` listener stays so that the redirect route keeps working.

```sh
kubectl apply -f gateway-bridge-two-hosts.yaml
kubectl -n starfleet get gateway bridge -o jsonpath='{range .status.listeners[*]}{.name}{" "}{.conditions[?(@.type=="ResolvedRefs")].status}{"\n"}{end}'
```

The command prints one line per listener with the status of its references.

## Wildcard host names

A listener host name may start with `*.` to cover every name one level below it, for example `*.example.test`. A listener with the exact name `bridge.example.test` takes priority for that name, and the wildcard covers the others. The certificate for a wildcard listener must also be valid for the wildcard name.

## Several certificates on one listener

The field `certificateRefs` is a list. A listener may hold more than one Secret. Support for more than one reference is optional in the Gateway API, and an implementation may use only the first. Do not rely on it. Use one listener per host name.

## What you know now

The proxy picks the certificate by SNI from listeners that share a port. Each listener has its own host name and Secret. Wildcards cover many names, and exact names win. One listener per host name is the portable design.

## Common pitfalls

> [!WARNING]
> - **Two listeners with the same host name on one port.** They conflict.
> - **A wildcard listener with a certificate for one name.** Other names fail certificate validation.
> - **Referencing a Secret from another namespace.** The reference is refused without a permission object.
