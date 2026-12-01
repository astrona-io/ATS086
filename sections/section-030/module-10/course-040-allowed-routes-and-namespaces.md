# Allowed Routes And Namespaces

A Gateway holds the certificates of a platform team. Application teams attach routes to it. The Gateway API keeps these two roles apart, and the listener field `allowedRoutes` is where the owner of the Gateway decides who may attach. In this part you learn that field and the rule for matching host names. Both decide whether a request reaches a backend.

## The roles

The Gateway API names three roles:

- The **infrastructure provider** supplies the GatewayClass.
- The **cluster operator** owns the Gateway and its certificates.
- The **application developer** owns the routes.

A route asks to attach to a Gateway through `parentRefs`. The Gateway accepts the route only if the listener allows it.

## The allowedRoutes field

Each listener has an `allowedRoutes` field with two parts, `namespaces` and `kinds`. The `namespaces.from` value decides which namespaces may attach routes:

- `Same` accepts routes from the namespace of the Gateway only. This is the default.
- `All` accepts routes from every namespace.
- `Selector` accepts routes from namespaces whose labels match `namespaces.selector`.

The `kinds` list limits the route kinds, for example to `HTTPRoute` only.

For a TLS listener, `Same` or `Selector` is the safe choice. Any route that attaches can answer for the host name with the certificate of the listener.

This version of the Gateway allows routes from namespaces that have the label `shared-gateway-access: "true"`, and only HTTPRoutes.

Save this as `gateway-selector.yaml`:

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

Apply it:

```sh
kubectl apply -f gateway-selector.yaml
```

Then read how many routes the listener holds:

```sh
kubectl -n starfleet get gateway bridge -o jsonpath='{.status.listeners[0].attachedRoutes}{"\n"}'
```

The count is `0` when no route from a matching namespace has attached. Note that the `starfleet` namespace itself has no such label. With `Selector`, even routes in the namespace of the Gateway need the label.

To let another team in, create its namespace and give it the label:

```sh
kubectl create namespace outpost
kubectl label namespace outpost shared-gateway-access=true
```

Routes in `outpost` that name the Gateway in `parentRefs` can now attach. Such a route must name the namespace of the Gateway in its parent reference, with `namespace: starfleet`.

## Host name matching

Namespace rules are not the only filter. A route attaches to a listener only if their host names overlap.

- A listener with `hostname: bridge.example.test` accepts routes whose `hostnames` hold that name, or a wildcard that covers it.
- A listener with a wildcard, such as `*.example.test`, accepts any route host name under that domain.
- A listener without a host name accepts any route host name.

When there is no overlap, the route condition `Accepted` is `False` with the reason `NoMatchingListenerHostname`. The fix is in the route or in the listener, not in the Secret.

## Which team can use which certificate

Every route that attaches to a listener is served with the certificate of that listener. So a team that attaches a route for `bridge.example.test` publishes its service under the certificate of the platform team. That team never holds the private key. This is by design: the key stays with the owner of the Gateway. Use `Selector` and namespace labels to decide which teams get this power.

The same care applies to the Secret. If the Secret lives in another namespace than the Gateway, a ReferenceGrant in the namespace of the Secret must allow it. Without the grant, the listener shows `RefNotPermitted`.

`allowedRoutes` decides which namespaces and route kinds may attach to a listener, with the values `Same`, `All` and `Selector`. Host names must overlap between the route and the listener. The private key stays with the owner of the Gateway, and routes use the certificate without ever reading it.

## Common pitfalls

> [!WARNING]
> - **Using `from: All` on a TLS listener.** Any team can attach a route and be served with the platform certificate.
> - **Forgetting the namespace label.** The route exists but never attaches.
> - **Fixing host names in the wrong object.** `NoMatchingListenerHostname` needs an overlap between the route and the listener.
> - **Leaving out the namespace in a cross-namespace `parentRefs`.** The route then looks for the Gateway in its own namespace.
