# Redirect Options And Status Codes

A redirect can change more than the scheme. It can also send the client to another host name, port or path. The status code decides whether browsers and caches remember the redirect. If you pick the wrong code while you test, browsers can keep a broken redirect for a long time. This page explains each field and when to use each code.

## The redirect fields

The `requestRedirect` block of the `RequestRedirect` filter has five fields:

- `scheme` sets `http` or `https`.
- `hostname` replaces the host name.
- `port` replaces the port.
- `path` replaces the path. Its `type` is `ReplaceFullPath` (the whole path) or `ReplacePrefixMatch` (only the part that matched a path prefix).
- `statusCode` sets the status code. The Gateway API v1.6 schema accepts `301`, `302`, `303`, `307` and `308`, and the default is `302`.

A field that you leave out keeps the value of the original request. That is why a redirect from HTTP to HTTPS needs only `scheme` and `statusCode`. Envoy Gateway builds the `Location` header from the original request and the fields you set.

## Choose a status code

The status code tells the client how long the new address is valid. `301` (Moved Permanently) says that the new address replaces the old one for good. Browsers and caches remember it and skip the old address next time. Use it for the final move from HTTP to HTTPS.

`302` (Found) says that the move is temporary. The client asks the old address again next time. Use it while you test, so that a mistake is not stored in browsers. `307` and `308` are the temporary and permanent codes that also tell the client to keep the request method, so a `POST` stays a `POST`. Support for `303`, `307` and `308` is an extended feature of the Gateway API, so not every implementation offers them.

## Redirect to another host name

A redirect can move a site to a new name. The route below answers requests for `old.example.test` with a temporary redirect to `bridge.example.test`. It attaches to the `https` listener.

Save this as `httproute-old-to-new.yaml`:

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

Apply it:

```sh
kubectl apply -f httproute-old-to-new.yaml
```

Then check the result. Read the reason of the `Accepted` condition on the route:

```sh
kubectl -n starfleet get httproute old-to-new -o jsonpath='{.status.parents[0].conditions[?(@.type=="Accepted")].reason}{"\n"}'
```

The reason is `NoMatchingListenerHostname`. A route attaches to a listener only when the host names overlap. The `https` listener accepts only `bridge.example.test`, so Envoy Gateway does not accept a route for `old.example.test`. To make this redirect work, you would add a listener for `old.example.test` with a certificate for that name.

![Diagram: a route attaches only when its host name matches the listener host name](images/route-hostname-match.svg)

The diagram shows the check that Envoy Gateway runs before it accepts a route.

## Avoid redirect loops

A redirect loop happens when the new address matches the same redirect again. For example, a redirect on the HTTPS listener that sends `https://bridge.example.test/` to `https://bridge.example.test/` sends the client back to the same rule forever. Browsers stop after a number of tries and show an error. Attach the HTTP-to-HTTPS redirect only to the HTTP listener, and an HTTPS request never meets it.

You now know which redirect fields exist, which status code to use when, and why the listener host name decides whether a route is accepted. The open question is how one Gateway serves two different host names, each with its own certificate.

## Common pitfalls

> [!WARNING]
> - **Testing with `301` first.** Browsers keep a wrong permanent redirect. Test with `302`, then switch to `301`.
> - **Redirecting to a host name that no listener serves.** The client follows the redirect and gets an error at the new address.
> - **A redirect on the HTTPS listener that points back to itself.** The client loops until it gives up.
> - **Expecting a route to attach to any host name.** The route host names must match a listener host name, or the route is not accepted.
