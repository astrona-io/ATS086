# RequestAuthentication

A RequestAuthentication tells the sidecar proxies which issuers they accept and where to find the keys. It checks tokens that arrive. It does not require that a token is present. This page writes one and tests it with three requests.

## The resource

The main fields are these.

- `selector` picks the workloads it applies to.
- `jwtRules` is a list of accepted issuers.
- In a rule, `issuer` must equal the `iss` claim, and the keys come from `jwksUri` (an address that serves the key set) or from `jwks` (the key set written inline). Use one of the two. With `jwksUri`, istiod fetches the key set and passes it to the proxies, so the proxies need no access to the identity provider.
- `fromHeaders` and `fromParams` say where the token is, if it is not in the `Authorization: Bearer` header.
- `forwardOriginalToken: true` passes the token to the application.

The playground has no identity provider on the network, so use `jwks` with the key set from the ConfigMap. Print the value, then paste it where the YAML below shows `<JWKS>`:

```sh
kubectl -n starfleet get configmap jwt-demo -o jsonpath='{.data.jwks}'; echo
```

Save this as `requestauthentication-probe.yaml`:

```yaml
apiVersion: security.istio.io/v1
kind: RequestAuthentication
metadata:
  name: probe-jwt
  namespace: starfleet
spec:
  selector:
    matchLabels:
      app: probe
  jwtRules:
  - issuer: testing@starfleet.example
    jwks: '<JWKS>'
```

Apply it:

```sh
kubectl apply -f requestauthentication-probe.yaml
```

The single quotes in the YAML keep the JSON as a string. Wait a few seconds for the sidecars to receive the configuration.

## Three requests

Send a request with the valid token, one with no token and one with a token that is not valid.

```sh
TOKEN="$(kubectl -n starfleet get configmap jwt-demo -o jsonpath='{.data.token}')"
kubectl -n starfleet exec shuttle -c client -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' -H "Authorization: Bearer $TOKEN" http://probe.starfleet:9898/healthz
kubectl -n starfleet exec shuttle -c client -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
kubectl -n starfleet exec shuttle -c client -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' -H "Authorization: Bearer not-a-token" http://probe.starfleet:9898/healthz
```

The first request prints `200` and the third prints `401`. The second also prints `200`. A request with no token has no identity, but the RequestAuthentication does not reject it. It only rejects tokens that fail verification. A token becomes required only when an AuthorizationPolicy asks for one.

## What you know now

A RequestAuthentication names accepted issuers and their keys. A valid token passes, an invalid token gets 401 from the proxy, and a missing token passes. Blocking requests without a token is a job for an authorization policy.

## Common pitfalls

> [!WARNING]
> - **Assuming that no token means rejection.** The request passes without an identity.
> - **An `issuer` that differs from the token by one character.** The proxy rejects the token with 401.
> - **Pasting the key set without the single quotes.** The YAML becomes invalid or the string is changed.
