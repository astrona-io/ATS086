---
draft: true
exam_objectives:
- Managing TLS Certificates for Gateway API
---
# Allowed Routes And Namespaces

A Gateway holds the certificates of a platform team, and application teams attach routes to it. Gateway API separates the two roles, and the field `allowedRoutes` is where the Gateway owner decides who may attach. This part explains that field and the matching rule for host names, because both decide whether a request reaches a backend.

## The roles

The infrastructure provider supplies the GatewayClass. The cluster operator owns the Gateway and its certificates. The application developer owns the routes. A route attaches to a Gateway with `parentRefs`, and the Gateway accepts the route only if its listener allows it.

## The `allowedRoutes` field

Each listener has `allowedRoutes` with two parts: `namespaces` and `kinds`.

- `namespaces.from: Same` accepts routes from the namespace of the Gateway only. This is the default.
- `namespaces.from: All` accepts routes from every namespace.
- `namespaces.from: Selector` accepts routes from namespaces whose labels match `namespaces.selector`.
- `kinds` limits the route kinds, for example to `HTTPRoute`.

For a TLS listener the safe choice is `Same` or `Selector`, because a route that attaches can use the certificate of the listener to answer for the host name.

Save this listener change as `gateway-selector.yaml`. It allows routes from namespaces with the label `shared-gateway-access: "true"`.

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: bridge
  namespace: starfleet
spec:
  gatewayClassName: eg
  listeners:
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
        from: Selector
        selector:
          matchLabels:
            shared-gateway-access: "true"
      kinds:
      - kind: HTTPRoute
```

<!-- astrona:playground:renew -->

Apply it and read the listener status.

```sh
kubectl apply -f gateway-selector.yaml
kubectl -n starfleet get gateway bridge -o jsonpath='{.status.listeners[0].attachedRoutes}{"\n"}'
```

The count is `0` when no matching namespace has attached a route. Label a namespace to allow it, and its routes can attach.

```sh
kubectl label namespace outpost shared-gateway-access=true
```

## Host name matching

A route attaches to a listener only if the host names overlap. A listener with `hostname: bridge.example.test` accepts routes whose `hostnames` include that name or a wildcard that covers it. A listener with a wildcard, such as `*.example.test`, accepts any route name under that domain. A listener without a host name accepts any route host name.

The route `Accepted` condition reports `NoMatchingListenerHostname` when no overlap exists. The fix is on the route or on the listener, not on the Secret.

## Which team can use which certificate

Because the listener holds the certificate, every route that attaches to it is served with that certificate. A team that attaches a route for `bridge.example.test` publishes under the platform's certificate without holding the key. This is the intended design: the key stays with the Gateway owner. Use `Selector` and per-namespace labels to control which teams get that power.

A Secret in a different namespace than the Gateway needs a ReferenceGrant in the Secret's namespace. Without it the listener shows `RefNotPermitted`.

## What you know now

`allowedRoutes` decides which namespaces and route kinds attach to a listener. The values are `Same`, `All` and `Selector`. Host names must overlap between route and listener. The key stays with the Gateway owner, and routes use the certificate without reading it.

## Common pitfalls

> [!WARNING]
> - **Using `from: All` on a TLS listener.** Any team can then attach a route and be served with the platform certificate.
> - **Forgetting the namespace label.** The route is created and never attaches.
> - **Fixing host names in the wrong object.** `NoMatchingListenerHostname` needs an overlap between route and listener.
