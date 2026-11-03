---
draft: true
exam_objectives:
- Managing TLS Certificates for Gateway API
---
# Two Listeners And A Redirect

Users who type `http://bridge.example.test` reach port 80, and a Gateway with only an HTTPS listener refuses that connection. This part adds a plain HTTP listener to the Gateway and a route that answers every request on it with a redirect to HTTPS.

## The Gateway with two listeners

A Gateway can hold several listeners. Each listener has a name, a port, a protocol and optionally a host name. The playground Gateway has a listener named `https`. Add a second one named `http` for port 80. Save this as `gateway-bridge.yaml`:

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
```

<!-- astrona:playground:renew -->

Apply it:

```sh
kubectl apply -f gateway-bridge.yaml
```

Envoy Gateway updates the proxy and opens port 80 on the proxy Service.

## Attaching a route to one listener

An HTTPRoute attaches to a Gateway with `parentRefs`. Without more fields it attaches to every listener that allows it. The field `sectionName` limits it to one listener. Save this as `httproute-bridge-redirect.yaml`:

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: bridge-redirect
  namespace: starfleet
spec:
  parentRefs:
  - name: bridge
    sectionName: http
  hostnames:
  - bridge.example.test
  rules:
  - filters:
    - type: RequestRedirect
      requestRedirect:
        scheme: https
        statusCode: 301
```

```sh
kubectl apply -f httproute-bridge-redirect.yaml
```

The filter `RequestRedirect` makes the proxy answer with status 301 and a `Location` header. The scheme changes to `https` and the host name and path stay the same. This route has no `backendRefs`, because the proxy answers itself.

## Testing

Find the address of the proxy Service of the Gateway, then request the HTTP address from `shuttle` without following the redirect.

```sh
ADDRESS="$(kubectl -n envoy-gateway-system get svc -l gateway.envoyproxy.io/owning-gateway-name=bridge,gateway.envoyproxy.io/owning-gateway-namespace=starfleet -o jsonpath='{.items[0].spec.clusterIP}')"
kubectl -n starfleet exec shuttle -- curl -s -m 8 --resolve bridge.example.test:80:"$ADDRESS" -o /dev/null -w '%{http_code} %{redirect_url}\n' http://bridge.example.test/healthz
```

The command prints `301` and the HTTPS address. The original route `bridge` stays attached to the `https` listener only if it has `sectionName: https`; otherwise it also attaches to port 80. Both routes then match the same request, and the behaviour is hard to predict.

## What you know now

A Gateway holds several listeners, and `sectionName` binds a route to one of them. The `RequestRedirect` filter answers with 301 and needs no backend. The redirect route belongs to the HTTP listener only.

## Common pitfalls

> [!WARNING]
> - **Leaving the application route attached to the HTTP listener.** Plain requests are then served or redirected unpredictably.
> - **Using an unreachable port in the redirect.** Leave the port out so that 443 is used for `https`.
> - **Applying the route before the listener is ready.** The route status shows `Accepted: False` with a reason.
