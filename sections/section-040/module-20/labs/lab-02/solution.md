# Deny Writes And Guard A Path — Solution

You solve this lab with one DENY policy and one ALLOW policy with two rules. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: look at the starting state

```sh
kubectl -n starfleet-086-040-02-02 get authorizationpolicy
kubectl -n starfleet-086-040-02-02 exec shuttle -c client -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-040-02-02:9898/env
```

The request prints `200`, because no policy selects `probe` yet.

## Step 2: deny writes (check `deny-writes`)

Istio checks DENY policies before ALLOW policies. A request that matches a DENY rule is refused, even when an ALLOW rule also matches it. Save this as `authorizationpolicy-probe-deny-writes.yaml`:

```yaml
apiVersion: security.istio.io/v1
kind: AuthorizationPolicy
metadata:
  name: probe-deny-writes
  namespace: starfleet-086-040-02-02
spec:
  selector:
    matchLabels:
      app: probe
  action: DENY
  rules:
  - to:
    - operation:
        methods:
        - POST
        - DELETE
```

Apply it and send a write:

```sh
kubectl apply -f authorizationpolicy-probe-deny-writes.yaml
kubectl -n starfleet-086-040-02-02 exec shuttle -c client -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' -X POST http://probe.starfleet-086-040-02-02:9898/
```

It prints `403`. A `GET` still works, because there is no ALLOW policy yet.

## Step 3: allow reads and guard /env (checks `reads-allowed`, `env-needs-header` and `unlisted-path-denied`)

Inside one rule, `from`, `to` and `when` must all match. Separate rules are alternatives: a request is allowed when any rule matches. The `when` key `request.headers[x-crew]` reads one HTTP header. Save this as `authorizationpolicy-probe-allow-reads.yaml`:

```yaml
apiVersion: security.istio.io/v1
kind: AuthorizationPolicy
metadata:
  name: probe-allow-reads
  namespace: starfleet-086-040-02-02
spec:
  selector:
    matchLabels:
      app: probe
  action: ALLOW
  rules:
  - from:
    - source:
        namespaces:
        - starfleet-086-040-02-02
    to:
    - operation:
        methods:
        - GET
        paths:
        - /
        - /version
  - from:
    - source:
        namespaces:
        - starfleet-086-040-02-02
    to:
    - operation:
        methods:
        - GET
        paths:
        - /env
    when:
    - key: request.headers[x-crew]
      values:
      - bridge
```

Apply it:

```sh
kubectl apply -f authorizationpolicy-probe-allow-reads.yaml
```

## Step 4: test the paths

```sh
for path in / /version /env /headers; do
  kubectl -n starfleet-086-040-02-02 exec shuttle -c client -- curl -s -m 5 -o /dev/null -w "$path %{http_code}\n" http://probe.starfleet-086-040-02-02:9898$path
done
kubectl -n starfleet-086-040-02-02 exec shuttle -c client -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' -H 'x-crew: bridge' http://probe.starfleet-086-040-02-02:9898/env
```

The loop prints `200` for `/` and `/version` and `403` for `/env` and `/headers`. The last command prints `200`. The policy takes a few seconds to reach the sidecar, so repeat a request that still shows the old result.

## Step 5: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> Putting the `when` condition into the first rule makes `/` and `/version` need the header too. Keep `/env` in its own rule.
>
> `paths` match the exact path. `/env` does not match `/env/`; use a prefix such as `/api/*` only when you mean it.
>
> `namespaces` and `principals` come from the peer certificate. They work only with mutual TLS between the sidecars.
