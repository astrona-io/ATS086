# Isolate A Namespace With Default Deny — Solution

You solve this lab with two NetworkPolicies. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: look at the starting state

Check the labels the policies will use, and that no policy exists yet:

```sh
kubectl -n starfleet-086-010-01-01 get pods --show-labels
kubectl -n outpost-086-010-01-01 get pods --show-labels
kubectl get networkpolicy -A
```

The server pods carry `app: probe` and `app: ledger`, and the client you must allow carries `app: shuttle`. Without any policy, every pod can reach every other pod.

## Step 2: deny all ingress in the namespace (check `default-deny-exists`)

An empty `podSelector` selects every pod in the namespace. Listing `Ingress` in `policyTypes` without any `ingress` rule isolates those pods for incoming traffic and allows nothing.

Save this as `networkpolicy-default-deny-ingress.yaml`:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny-ingress
  namespace: starfleet-086-010-01-01
spec:
  podSelector: {}
  policyTypes:
  - Ingress
```

Apply it:

```sh
kubectl apply -f networkpolicy-default-deny-ingress.yaml
```

From now on, no pod in `starfleet-086-010-01-01` accepts a connection. `shuttle` cannot reach `probe` either, until you add the allow policy.

## Step 3: allow shuttle to reach probe (checks `shuttle-reaches-probe`, `drifter-is-blocked` and `allow-rule-names-port`)

Add a second policy that selects only the `probe` pods. Its `from` entry has a `podSelector` without a `namespaceSelector`, so it matches pods in `starfleet-086-010-01-01` only. The `ports` list limits the rule to TCP 9898.

Save this as `networkpolicy-allow-shuttle-to-probe.yaml`:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-shuttle-to-probe
  namespace: starfleet-086-010-01-01
spec:
  podSelector:
    matchLabels:
      app: probe
  policyTypes:
  - Ingress
  ingress:
  - from:
    - podSelector:
        matchLabels:
          app: shuttle
    ports:
    - protocol: TCP
      port: 9898
```

Apply it:

```sh
kubectl apply -f networkpolicy-allow-shuttle-to-probe.yaml
```

Policies add up. The `probe` pods now accept exactly what the allow policy permits. Every other pod in the namespace still accepts nothing.

## Step 4: test allowed and blocked clients

The option `-m 3` stops `curl` after three seconds, and `-w` prints the HTTP status:

```sh
kubectl -n starfleet-086-010-01-01 exec shuttle -- curl -s -m 3 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-010-01-01:9898/healthz
kubectl -n outpost-086-010-01-01 exec drifter -- curl -s -m 3 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-010-01-01:9898/healthz
kubectl -n starfleet-086-010-01-01 exec shuttle -- curl -s -m 3 -o /dev/null -w '%{http_code}\n' http://ledger.starfleet-086-010-01-01:9898/healthz
```

The first command must print `200`. The other two must print `000` after three seconds, and `kubectl` reports that the command exited with code 28. Exit code 28 means a timeout: Cilium dropped the packets.

## Step 5: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> Do not put rules in `default-deny-ingress`. A default deny allows nothing; the allow rule belongs in its own policy.
>
> Do not use `podSelector: {}` as the peer of the allow rule. It admits every pod of `starfleet-086-010-01-01`, not only `shuttle`.
>
> Do not leave out `ports`. A rule without ports allows every port of the `probe` pods.
>
> Do not add a policy in `outpost-086-010-01-01`. The block must come from the policies that protect `probe`.
