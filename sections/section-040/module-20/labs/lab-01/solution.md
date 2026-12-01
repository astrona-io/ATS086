# Allow One Workload Identity — Solution

You solve this lab with one AuthorizationPolicy. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: look at the starting state

```sh
kubectl -n starfleet-086-040-02-01 get authorizationpolicy,peerauthentication
kubectl -n starfleet-086-040-02-01 get pods -o custom-columns=NAME:.metadata.name,SA:.spec.serviceAccountName
kubectl -n starfleet-086-040-02-01 exec scout -c client -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-040-02-01:9898/
```

There is no AuthorizationPolicy, so `scout` gets `200`.

## Step 2: write the policy (check `allow-policy`)

With strict mutual TLS, the sidecar of `probe` knows the identity of each caller from its certificate. Istio writes that identity as a SPIFFE ID, `spiffe://cluster.local/ns/<namespace>/sa/<service account>`. In `principals` you leave out the `spiffe://` prefix.

Save this as `authorizationpolicy-probe-allow-shuttle.yaml`:

```yaml
apiVersion: security.istio.io/v1
kind: AuthorizationPolicy
metadata:
  name: probe-allow-shuttle
  namespace: starfleet-086-040-02-01
spec:
  selector:
    matchLabels:
      app: probe
  action: ALLOW
  rules:
  - from:
    - source:
        principals:
        - cluster.local/ns/starfleet-086-040-02-01/sa/shuttle
```

Apply it:

```sh
kubectl apply -f authorizationpolicy-probe-allow-shuttle.yaml
```

## Step 3: test both clients (checks `shuttle-allowed` and `scout-denied`)

```sh
kubectl -n starfleet-086-040-02-01 exec shuttle -c client -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-040-02-01:9898/
kubectl -n starfleet-086-040-02-01 exec scout -c client -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-040-02-01:9898/
```

The first prints `200` and the second prints `403`. Once an ALLOW policy selects a workload, every request that matches no ALLOW rule is denied. The policy takes a few seconds to reach the sidecar, so repeat a request that still shows the old result.

## Step 4: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> Writing `spiffe://cluster.local/ns/...` in `principals` matches nobody, so `shuttle` also gets 403.
>
> A principal exists only when the caller uses mutual TLS. If you weaken the PeerAuthentication, a plain caller has no principal and an ALLOW rule on principals never matches it.
>
> A policy with `spec: {}` denies every request. Do not leave out `rules`.
