---
exam_objectives:
- Implementing Pod-level Authentication and Authorization
---
# Playground Guide: Require A Valid JWT On A Workload

Work in a shell on your own computer. `kubectl`, the Kubernetes command-line tool, normally already points at the playground cluster after the playground starts. A kubeconfig is the file that tells `kubectl` which cluster to use and which credentials to send. To be sure that you work on the playground and not on another cluster, select the playground's kubeconfig and check the context:

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-playground-040-04)"
test "$(kubectl config current-context)" = "kind-astro-ats-086-playground-040-04" || exit 1
```

The `test` line stops the shell when the context belongs to another cluster. Keep this shell open while you work through the pages of the module.

## Look at the starting state

This playground is a `kind` cluster with Istio 1.31.4 in sidecar mode. The `starfleet` namespace runs the `probe` web server and the `shuttle` and `scout` client pods, all with a sidecar. The ConfigMap `jwt-demo` holds a public key set (key `jwks`) and a token signed with the matching private key (key `token`). The token has the issuer `testing@starfleet.example` and the subject `shuttle-user`, and it is valid for 30 days after the start.

```sh
kubectl -n starfleet get pods
kubectl -n starfleet get configmap jwt-demo -o jsonpath='{.data.jwks}'; echo
```

## Verify tokens

Save this as `requestauthentication-probe-jwt.yaml`, and replace `<JWKS>` with the key set that the last command printed:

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
kubectl apply -f requestauthentication-probe-jwt.yaml
```

## Require a token

Save this as `authorizationpolicy-probe-require-jwt.yaml`:

```yaml
apiVersion: security.istio.io/v1
kind: AuthorizationPolicy
metadata:
  name: probe-require-jwt
  namespace: starfleet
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

## Check the result

Wait a few seconds, then send a request with the valid token, one with no token and one with a bad token:

```sh
TOKEN="$(kubectl -n starfleet get configmap jwt-demo -o jsonpath='{.data.token}')"
kubectl -n starfleet exec shuttle -c client -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' -H "Authorization: Bearer $TOKEN" http://probe.starfleet:9898/
kubectl -n starfleet exec shuttle -c client -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/
kubectl -n starfleet exec shuttle -c client -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' -H "Authorization: Bearer not-a-token" http://probe.starfleet:9898/
```

The results are `200`, `403` and `401`. Delete the AuthorizationPolicy and repeat the request with no token: it prints `200` again, because a RequestAuthentication alone does not require a token.

## Clean up

```sh
kubectl -n starfleet delete authorizationpolicy,requestauthentication --all
```

## Common pitfalls

> [!WARNING]
> - **Expecting a RequestAuthentication alone to block requests without a token.** It only rejects invalid tokens.
> - **Writing only the subject in `requestPrincipals`.** The value is `<iss>/<sub>`.
> - **Pasting the key set without single quotes.** The JSON must stay one YAML string.
