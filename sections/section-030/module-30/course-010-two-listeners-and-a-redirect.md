# Two Listeners And A Redirect

A user who types `http://bridge.example.test` connects to port 80. The playground Gateway has only an HTTPS listener on port 443, so the proxy does not accept that connection at all. On this page, you add a plain HTTP listener on port 80 and a route that answers every request on it with a redirect to HTTPS. A redirect is a response with a 3xx status code and a `Location` header that tells the client which address to request instead.

## A Gateway with two listeners

A Gateway can hold several listeners. Each listener has a name, a port, a protocol and, optionally, a host name. The playground Gateway has one listener named `https`. The Gateway below keeps it and adds a second listener named `http` for port 80.

Save this as `gateway-bridge.yaml`:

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

Apply it:

```sh
kubectl apply -f gateway-bridge.yaml
```

Envoy Gateway reads the new listener, updates the Envoy proxy and opens port 80 on the proxy Service. The proxy Service is the Kubernetes Service that Envoy Gateway creates for each Gateway in the `envoy-gateway-system` namespace.

## Attach a route to one listener

An HTTPRoute attaches to a Gateway through `parentRefs`. Without more fields, it attaches to every listener that allows it. The field `sectionName` names one listener, and the route then attaches to that listener only. The playground route `bridge` already has `sectionName: https`, so it serves only HTTPS requests.

The redirect route below attaches only to the `http` listener. Save this as `httproute-bridge-redirect.yaml`:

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

Apply it:

```sh
kubectl apply -f httproute-bridge-redirect.yaml
```

The `RequestRedirect` filter makes the Envoy proxy answer the request itself. It sends status 301 and a `Location` header with the scheme changed to `https`. The host name and the path stay the same. The route has no `backendRefs`, because no request goes on to a backend.

![Diagram: the HTTP listener answers with a redirect, the HTTPS listener sends the request to probe](images/http-redirect-flow.svg)

The diagram shows the two paths: a plain request gets a 301 from the proxy, and the HTTPS request reaches `probe`.

## Test the redirect

The name `bridge.example.test` does not exist in any DNS server. The `curl` option `--resolve` tells `curl` which address to use for a name, so you can send the request to the proxy Service and still send the right host name. First, store the address of the proxy Service. Then request the HTTP address from `shuttle` without following the redirect:

```sh
ADDRESS="$(kubectl -n envoy-gateway-system get svc -l gateway.envoyproxy.io/owning-gateway-name=bridge,gateway.envoyproxy.io/owning-gateway-namespace=starfleet -o jsonpath='{.items[0].spec.clusterIP}')"
kubectl -n starfleet exec shuttle -- curl -s -m 8 --resolve bridge.example.test:80:"$ADDRESS" -o /dev/null -w '%{http_code} %{redirect_url}\n' http://bridge.example.test/healthz
```

The command prints the status code `301` and the new address, which starts with `https://bridge.example.test`. The redirect has no port in it. When the scheme changes and you set no port, the Gateway API uses the standard port of the new scheme, which is 443 for `https`.

Now follow the whole path to the backend. The option `-k` skips the certificate check here, because the playground certificate is self-signed:

```sh
kubectl -n starfleet exec shuttle -- curl -sk -m 8 -L --resolve bridge.example.test:80:"$ADDRESS" --resolve bridge.example.test:443:"$ADDRESS" -o /dev/null -w '%{http_code}\n' http://bridge.example.test/healthz
```

The command prints `200`. The `-L` option makes `curl` follow the redirect, so the second request goes to port 443 and reaches `probe`.

You now have a Gateway that accepts plain requests and sends them to HTTPS. The redirect used only `scheme` and `statusCode`. The open question is what the other redirect fields do and which status code to choose.

## Common pitfalls

> [!WARNING]
> - **Leaving out `sectionName`.** A route without it attaches to every listener that allows it. An application route then also serves plain HTTP, and a redirect route also catches HTTPS requests.
> - **Forgetting the HTTP listener.** A redirect route needs a listener on port 80 to attach to. Without it, the route is not accepted.
> - **Setting a port in the redirect that nobody serves.** Leave `port` out, so the client uses 443 for `https`.
> - **Testing by name without `--resolve`.** The example host names do not resolve in DNS, so send the name to the proxy Service address.
