# Allow One HTTP Path With CiliumNetworkPolicy — Solution

You solve this lab with one CiliumNetworkPolicy that has a layer 7 HTTP rule. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: look at the starting state

Check the labels the policy will use, and that no policy exists yet:

```sh
kubectl -n starfleet-086-010-03-01 get pods --show-labels
kubectl -n outpost-086-010-03-01 get pods --show-labels
kubectl get networkpolicy,ciliumnetworkpolicy,ciliumclusterwidenetworkpolicy -A
```

The server pods carry `app: probe` and the client you must allow carries `app: shuttle`. Without a policy, both clients reach every path:

```sh
kubectl -n starfleet-086-010-03-01 exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-010-03-01:9898/version
kubectl -n outpost-086-010-03-01 exec drifter -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-010-03-01:9898/healthz
```

Both commands print `200`.

## Step 2: write the policy (check `policy-exists`)

A CiliumNetworkPolicy picks the pods it protects with `endpointSelector`. The `ingress` rule names the allowed client with `fromEndpoints`. A selector without a namespace label matches pods in the policy's own namespace only. The `toPorts` entry limits the rule to TCP 9898, and its `rules.http` list sends the traffic through the Envoy proxy on the node, which compares the method and the path of each request.

Save this as `ciliumnetworkpolicy-probe-l7.yaml`:

```yaml
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: probe-l7
  namespace: starfleet-086-010-03-01
spec:
  endpointSelector:
    matchLabels:
      app: probe
  ingress:
  - fromEndpoints:
    - matchLabels:
        app: shuttle
    toPorts:
    - ports:
      - port: "9898"
        protocol: TCP
      rules:
        http:
        - method: GET
          path: /healthz
```

Apply it and read it back:

```sh
kubectl apply -f ciliumnetworkpolicy-probe-l7.yaml
kubectl -n starfleet-086-010-03-01 get cnp probe-l7 -o yaml
```

The port is a string, `"9898"`. The method and the path are regular expressions, so `/healthz` matches that path only.

## Step 3: test the allowed request (check `healthz-allowed`)

```sh
kubectl -n starfleet-086-010-03-01 exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-010-03-01:9898/healthz
```

The command prints `200`. The request matches the only HTTP rule.

## Step 4: test the denied requests (check `version-denied`)

```sh
kubectl -n starfleet-086-010-03-01 exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-010-03-01:9898/version
kubectl -n starfleet-086-010-03-01 exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' -X POST http://probe.starfleet-086-010-03-01:9898/healthz
```

Both commands print `403` at once. The connection from `shuttle` is allowed, so it reaches the proxy, and the proxy answers with HTTP 403 because no HTTP rule matches the request.

## Step 5: test the blocked client (check `drifter-blocked`)

```sh
kubectl -n outpost-086-010-03-01 exec drifter -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-010-03-01:9898/healthz
```

The command prints `000` after five seconds and curl ends with exit code 28, a timeout. `drifter` is not in `fromEndpoints`, so Cilium drops its packets before they reach the proxy. A drop gives no answer; a layer 7 denial gives HTTP 403.

## Step 6: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> Do not write `podSelector`. A CiliumNetworkPolicy uses `endpointSelector` and `fromEndpoints`.
>
> Do not leave out `toPorts`. The HTTP rule belongs to a `toPorts` entry, and a rule without ports allows every port.
>
> Do not add a second HTTP rule or a wider path such as `/.*`. Then `/version` or `POST /healthz` passes and the 403 check fails.
>
> Do not add a namespace label that matches `outpost-086-010-03-01`. `drifter` must stay blocked.
