# Redirect HTTP To HTTPS On A Gateway — Solution

You solve this lab with a second listener and a route that only redirects. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: look at the starting state

```sh
kubectl -n starfleet-086-030-03-01 get gateway bridge -o jsonpath='{range .spec.listeners[*]}{.name} {.protocol} {.port}{"\n"}{end}'
kubectl -n starfleet-086-030-03-01 get httproute bridge -o jsonpath='{.spec.parentRefs}{"\n"}'
```

The Gateway has only the listener `https`, and the route `bridge` names it with `sectionName: https`.

## Step 2: add the HTTP listener (check `http-listener`)

A Gateway can have several listeners. Each needs its own name and its own port or host name. Apply the whole Gateway again with both listeners, so the `https` listener stays as it was.

Save this as `gateway-bridge.yaml`:

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: bridge
  namespace: starfleet-086-030-03-01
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

Apply it:

```sh
kubectl apply -f gateway-bridge.yaml
```

## Step 3: create the redirect route (check `redirect-route-accepted`)

The `RequestRedirect` filter answers the request itself, so the rule has no `backendRefs`. `sectionName: http` attaches the route to the HTTP listener only. Without it, the route would also attach to `https`, and HTTPS users would be redirected in a loop.

Save this as `httproute-bridge-redirect.yaml`:

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: bridge-redirect
  namespace: starfleet-086-030-03-01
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

Apply it and read the route status:

```sh
kubectl apply -f httproute-bridge-redirect.yaml
kubectl -n starfleet-086-030-03-01 get httproute bridge-redirect -o jsonpath='{range .status.parents[0].conditions[*]}{.type}={.status}{"\n"}{end}'
```

`Accepted` and `ResolvedRefs` must be `True`.

## Step 4: test both schemes (checks `http-redirects` and `https-still-works`)

```sh
PROXY_IP=$(kubectl -n envoy-gateway-system get service -l gateway.envoyproxy.io/owning-gateway-name=bridge,gateway.envoyproxy.io/owning-gateway-namespace=starfleet-086-030-03-01 -o jsonpath='{.items[0].spec.clusterIP}')
kubectl -n starfleet-086-030-03-01 exec shuttle -- curl -sS -o /dev/null -w '%{http_code} %{redirect_url}\n' --resolve "bridge.example.test:80:$PROXY_IP" http://bridge.example.test/healthz
kubectl -n starfleet-086-030-03-01 exec shuttle -- curl -sS -o /dev/null -w '%{http_code}\n' --cacert /etc/bridge-ca/ca.crt --resolve "bridge.example.test:443:$PROXY_IP" https://bridge.example.test/healthz
```

The first command must print `301` and a URL that starts with `https://bridge.example.test/`. The second must print `200`.

## Step 5: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> Do not leave out `sectionName: http` on the redirect route. A route without it attaches to every listener whose host name matches, including `https`.
>
> Do not add `backendRefs` to the redirect rule. The filter answers every request, and the check rejects a route that also sends traffic on.
>
> Do not apply a Gateway that lists only the new listener. `kubectl apply` replaces the whole list, and the `https` listener would disappear.
