---
draft: true
exam_objectives:
- Managing TLS Certificates for Gateway API
---
# Redirect Options And Status Codes

A redirect has more settings than the scheme. The status code decides whether clients and caches remember the redirect, and the host name, port and path can change as well. This part lists those settings and when to use each one.

## The fields

The `requestRedirect` block accepts these fields.

- `scheme` is `http` or `https`.
- `hostname` replaces the host name.
- `port` replaces the port.
- `path` replaces the path, either fully or by prefix.
- `statusCode` is `301` or `302`.

A field that you leave out keeps the value of the original request. This is why a redirect from HTTP to HTTPS needs only `scheme` and `statusCode`.

## 301 and 302

The status `301` (Moved Permanently) tells clients and caches that the new address replaces the old one. Browsers remember it. Use it for the permanent move from HTTP to HTTPS. The status `302` (Found) is temporary and clients ask again next time. Use it while you test, so that a mistake is not cached by browsers.

## Redirecting to another host name

A redirect can also move a site to a new name. Save this as `httproute-old-to-new.yaml`:

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: old-to-new
  namespace: starfleet
spec:
  parentRefs:
  - name: bridge
    sectionName: https
  hostnames:
  - old.example.test
  rules:
  - filters:
    - type: RequestRedirect
      requestRedirect:
        hostname: bridge.example.test
        statusCode: 302
```

<!-- astrona:playground:renew -->

The route attaches to the `https` listener. For it to match, the listener must accept the host name `old.example.test`. A listener with the host name `bridge.example.test` does not accept it, and the route stays not accepted.

```sh
kubectl apply -f httproute-old-to-new.yaml
kubectl -n starfleet get httproute old-to-new -o jsonpath='{.status.parents[0].conditions[?(@.type=="Accepted")].reason}{"\n"}'
```

The reason printed is `NoMatchingListenerHostname`, because no listener allows that host name.

## Redirect loops

A redirect loop happens when the destination of a redirect matches the same redirect again. For example, a rule that redirects HTTPS to HTTPS with a different path prefix, where the new path matches the rule. Attach the redirect to the HTTP listener only, and a plain request to the HTTPS listener never meets it.

## What you know now

The `requestRedirect` block changes scheme, host name, port or path. A field that you leave out keeps the request value. Status 301 is remembered and 302 is not. A route needs a listener that accepts its host name, and a redirect on the wrong listener can loop.

## Common pitfalls

> [!WARNING]
> - **Testing with 301 first.** Browsers keep a wrong permanent redirect.
> - **Redirecting to a host name that the Gateway does not serve.** The client gets an error at the new address.
> - **Attaching the redirect to the HTTPS listener.** It can redirect every request.
