# Lock Down A Namespace In Both Directions — Solution

You solve this task with three NetworkPolicies: a default deny, then one allow policy for each side of the connection. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: look at the starting state

```sh
kubectl -n starfleet-086-010-02-03 get pods --show-labels
kubectl -n outpost-086-010-02-03 get pods --show-labels
kubectl get networkpolicy -A
```

## Step 2: deny everything (check `default-deny-all`)

Listing both `Ingress` and `Egress` without rules isolates every pod in both directions.

Save this as `networkpolicy-default-deny-all.yaml`:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny-all
  namespace: starfleet-086-010-02-03
spec:
  podSelector: {}
  policyTypes:
  - Ingress
  - Egress
```

Apply it:

```sh
kubectl apply -f networkpolicy-default-deny-all.yaml
```

Now even DNS fails for the pods in `starfleet-086-010-02-03`.

## Step 3: let shuttle leave (checks `shuttle-reaches-probe` and `shuttle-blocked-from-ledger`)

A connection needs two permissions: egress from the source and ingress into the destination. This policy gives `shuttle` the egress part, plus DNS.

Save this as `networkpolicy-shuttle-egress.yaml`:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: shuttle-egress
  namespace: starfleet-086-010-02-03
spec:
  podSelector:
    matchLabels:
      app: shuttle
  policyTypes:
  - Egress
  egress:
  - to:
    - podSelector:
        matchLabels:
          app: probe
    ports:
    - protocol: TCP
      port: 9898
  - to:
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: kube-system
      podSelector:
        matchLabels:
          k8s-app: kube-dns
    ports:
    - protocol: UDP
      port: 53
    - protocol: TCP
      port: 53
```

Apply it:

```sh
kubectl apply -f networkpolicy-shuttle-egress.yaml
```

## Step 4: let traffic into probe (checks `shuttle-reaches-probe` and `auditor-reaches-probe-drifter-blocked`)

The `from` list has two items, which means OR. The first item admits `shuttle` from the same namespace. The second item has a namespace selector and a pod selector together, which means AND: a pod labelled `role: auditor` in `outpost-086-010-02-03`.

Save this as `networkpolicy-probe-ingress.yaml`:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: probe-ingress
  namespace: starfleet-086-010-02-03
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
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: outpost-086-010-02-03
      podSelector:
        matchLabels:
          role: auditor
    ports:
    - protocol: TCP
      port: 9898
```

Apply it:

```sh
kubectl apply -f networkpolicy-probe-ingress.yaml
```

`auditor` needs no egress rule: `outpost-086-010-02-03` has no policy, so its pods may send anywhere.

## Step 5: test the connections

```sh
kubectl -n starfleet-086-010-02-03 exec shuttle -- curl -s -m 3 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-010-02-03:9898/healthz
kubectl -n starfleet-086-010-02-03 exec shuttle -- curl -s -m 3 -o /dev/null -w '%{http_code}\n' http://ledger.starfleet-086-010-02-03:9898/healthz
kubectl -n outpost-086-010-02-03 exec auditor -- curl -s -m 3 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-010-02-03:9898/healthz
kubectl -n outpost-086-010-02-03 exec drifter -- curl -s -m 3 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-010-02-03:9898/healthz
```

The first and third commands print `200`. The second and fourth print `000` after three seconds and exit with code 28, a timeout.

## Step 6: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> Do not stop after the egress policy. With a default deny on both directions, `probe` also needs an ingress rule.
>
> Do not forget DNS in `shuttle-egress`. The default deny blocks lookups, and requests by Service name fail.
>
> Do not write the auditor peer as two list items. That admits every pod in `outpost-086-010-02-03`, including `drifter`.
>
> Do not add rules to `default-deny-all`. Keep the deny and the allows in separate policies.
