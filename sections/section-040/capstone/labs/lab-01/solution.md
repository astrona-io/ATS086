# Workload Identity Capstone — Solution

You solve this capstone with one PeerAuthentication and one AuthorizationPolicy. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: look at the starting state

```sh
kubectl -n starfleet-086-040-cap get peerauthentication,authorizationpolicy
kubectl -n outpost-086-040-cap exec drifter -c client -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-040-cap:9898/
```

No policy exists, and `drifter` gets `200`.

## Step 2: require strict mutual TLS (check `strict-mtls`)

Save this as `peerauthentication-default.yaml`:

```yaml
apiVersion: security.istio.io/v1
kind: PeerAuthentication
metadata:
  name: default
  namespace: starfleet-086-040-cap
spec:
  mtls:
    mode: STRICT
```

Apply it:

```sh
kubectl apply -f peerauthentication-default.yaml
```

## Step 3: allow only reads from shuttle (check `read-only-policy`)

The rule combines a source (`from`) and an operation (`to`). Both must match. Save this as `authorizationpolicy-probe-read-only-shuttle.yaml`:

```yaml
apiVersion: security.istio.io/v1
kind: AuthorizationPolicy
metadata:
  name: probe-read-only-shuttle
  namespace: starfleet-086-040-cap
spec:
  selector:
    matchLabels:
      app: probe
  action: ALLOW
  rules:
  - from:
    - source:
        principals:
        - cluster.local/ns/starfleet-086-040-cap/sa/shuttle
    to:
    - operation:
        methods:
        - GET
```

Apply it:

```sh
kubectl apply -f authorizationpolicy-probe-read-only-shuttle.yaml
```

## Step 4: test every caller (checks `shuttle-reads-only` and `others-refused`)

```sh
kubectl -n starfleet-086-040-cap exec shuttle -c client -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-040-cap:9898/
kubectl -n starfleet-086-040-cap exec shuttle -c client -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' -X POST http://probe.starfleet-086-040-cap:9898/
kubectl -n starfleet-086-040-cap exec scout -c client -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-040-cap:9898/
kubectl -n outpost-086-040-cap exec drifter -c client -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-040-cap:9898/
```

The commands print `200`, `403`, `403` and `000`. The last one ends with exit code 56: the sidecar of `probe` reset the plain connection before any HTTP was read. The policies take a few seconds to reach the sidecar, so repeat a request that still shows the old result.

## Step 5: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> Two separate rules, one with `from` and one with `to`, are alternatives. Then `scout` may send `GET` and `shuttle` may send `POST`. Keep both in one rule.
>
> `drifter` gets 403, not a reset, when the namespace policy is still permissive. The reset proves that strict mutual TLS is in place.
