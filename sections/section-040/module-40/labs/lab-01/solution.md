# Require A Valid JWT On A Workload — Solution

You solve this lab with one RequestAuthentication and one AuthorizationPolicy. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: look at the starting state

```sh
kubectl -n starfleet-086-040-04-01 exec shuttle -c client -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-040-04-01:9898/
kubectl -n starfleet-086-040-04-01 get configmap jwt-demo -o jsonpath='{.data.jwks}'; echo
```

The request prints `200`, because nothing checks tokens yet. The second command prints the key set that you need in the next step.

## Step 2: create the RequestAuthentication (check `requestauthentication-exists`)

A RequestAuthentication tells the sidecar which issuers it trusts and which keys check their signatures. `jwks` holds the key set inline; `jwksUri` would point at a URL that serves it instead.

Paste the key set where the YAML shows `<JWKS>`, inside the single quotes. Save this as `requestauthentication-probe-jwt.yaml`:

```yaml
apiVersion: security.istio.io/v1
kind: RequestAuthentication
metadata:
  name: probe-jwt
  namespace: starfleet-086-040-04-01
spec:
  selector:
    matchLabels:
      app: probe
  jwtRules:
  - issuer: testing@starfleet.example
    jwks: '<JWKS>'
```

Apply it and send a bad token:

```sh
kubectl apply -f requestauthentication-probe-jwt.yaml
kubectl -n starfleet-086-040-04-01 exec shuttle -c client -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' -H 'Authorization: Bearer not-a-token' http://probe.starfleet-086-040-04-01:9898/
kubectl -n starfleet-086-040-04-01 exec shuttle -c client -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-040-04-01:9898/
```

The bad token gets `401`. The request without a token still gets `200`: a RequestAuthentication rejects invalid tokens but does not demand one.

## Step 3: require a request principal (check `require-token-policy`)

A valid token gives the request a request principal, written `<issuer>/<subject>`. Save this as `authorizationpolicy-probe-require-jwt.yaml`:

```yaml
apiVersion: security.istio.io/v1
kind: AuthorizationPolicy
metadata:
  name: probe-require-jwt
  namespace: starfleet-086-040-04-01
spec:
  selector:
    matchLabels:
      app: probe
  action: ALLOW
  rules:
  - from:
    - source:
        requestPrincipals:
        - testing@starfleet.example/shuttle-user
```

Apply it:

```sh
kubectl apply -f authorizationpolicy-probe-require-jwt.yaml
```

## Step 4: check the cases (checks `valid-token-allowed` and `missing-token-denied`)

```sh
TOKEN="$(kubectl -n starfleet-086-040-04-01 get configmap jwt-demo -o jsonpath='{.data.token}')"
kubectl -n starfleet-086-040-04-01 exec shuttle -c client -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' -H "Authorization: Bearer $TOKEN" http://probe.starfleet-086-040-04-01:9898/
kubectl -n starfleet-086-040-04-01 exec shuttle -c client -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-040-04-01:9898/
```

The commands print `200` and `403`. The policy takes a few seconds to reach the sidecar, so repeat a request that still shows the old result.

## Step 5: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> With only the RequestAuthentication, the request without a token gets 200, not 403. The AuthorizationPolicy with `requestPrincipals` closes that gap.
>
> The issuer must match the `iss` claim of the token exactly. A different issuer makes every token invalid.
>
> `requestPrincipals: ["*"]` accepts any valid token from any trusted issuer. The task names one subject.
