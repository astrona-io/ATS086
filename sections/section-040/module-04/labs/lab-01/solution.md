# Require A Valid JWT On A Workload: Solution

Connect to the cluster first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-lab-040-04-01)"
```

## Step 1: Read the starting state

```sh
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
kubectl -n starfleet get configmap jwt-demo -o jsonpath='{.data.jwks}'; echo
```

The request prints 200 because nothing checks tokens yet. The second command prints the key set that you need in the next step.

## Step 2: Create the RequestAuthentication

Paste the key set where the YAML shows `<JWKS>`, inside the single quotes. Save this as `requestauthentication-probe.yaml`:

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

## Step 3: Require a request principal

Save this as `authorizationpolicy-require-jwt.yaml`:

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
        - "*"
```

Apply it:

```sh
kubectl apply -f authorizationpolicy-require-jwt.yaml
```

## Step 4: Check the three cases

```sh
TOKEN="$(kubectl -n starfleet get configmap jwt-demo -o jsonpath='{.data.token}')"
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' -H "Authorization: Bearer $TOKEN" http://probe.starfleet:9898/healthz
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' -H "Authorization: Bearer not-a-token" http://probe.starfleet:9898/healthz
```

The three commands must print 200, 403 and 401. The policy takes a few seconds to reach the sidecars, so repeat a request that still shows the old result.

Submit with `astrona submit -c sections/section-040/module-04/labs/lab-01`, then remove the environment with `astrona destroy ats-086-lab-040-04-01`.

## Common pitfalls

> [!WARNING]
> With only the RequestAuthentication, the request without a token prints 200, not 403. The AuthorizationPolicy with `requestPrincipals` closes that gap.
