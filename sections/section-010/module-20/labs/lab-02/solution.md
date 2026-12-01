# Allow One Pod From One Namespace — Solution

You solve this lab with one ingress NetworkPolicy whose peer combines a namespace selector and a pod selector. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: look at the starting state

```sh
kubectl get namespace outpost-086-010-02-02 relay-086-010-02-02 --show-labels
kubectl -n outpost-086-010-02-02 get pods --show-labels
kubectl -n relay-086-010-02-02 get pods --show-labels
```

Both client namespaces carry `zone: frontier`, so that label cannot tell them apart. Every namespace also carries `kubernetes.io/metadata.name: <name>`. Kubernetes sets it, and nobody can change it, so it selects exactly one namespace.

## Step 2: write the policy (checks `namespace-selected-by-name`, `auditor-reaches-probe`, `drifter-blocked` and `relay-auditor-blocked`)

The `from` list holds one item with two selectors. In one item, both must match: the pod must carry `role: auditor` and live in `outpost-086-010-02-02`. Two separate items would mean OR, and would admit every pod of `outpost-086-010-02-02` and every auditor of `starfleet-086-010-02-02`.

Save this as `networkpolicy-probe-from-auditors.yaml`:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: probe-from-auditors
  namespace: starfleet-086-010-02-02
spec:
  podSelector:
    matchLabels:
      app: probe
  policyTypes:
  - Ingress
  ingress:
  - from:
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: outpost-086-010-02-02
      podSelector:
        matchLabels:
          role: auditor
    ports:
    - protocol: TCP
      port: 9898
```

Apply it:

```sh
kubectl apply -f networkpolicy-probe-from-auditors.yaml
```

Because the policy selects the `probe` pods for ingress, they are now isolated. They accept only what the rule allows.

## Step 3: test the three clients

```sh
kubectl -n outpost-086-010-02-02 exec auditor -- curl -s -m 3 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-010-02-02:9898/healthz
kubectl -n outpost-086-010-02-02 exec drifter -- curl -s -m 3 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-010-02-02:9898/healthz
kubectl -n relay-086-010-02-02 exec wayfarer -- curl -s -m 3 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-010-02-02:9898/healthz
```

The first command prints `200`. The other two print `000` after three seconds and exit with code 28, a timeout.

## Step 4: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> Do not select the namespace by `zone: frontier`. It matches `relay-086-010-02-02` too, and `wayfarer` gets through.
>
> Do not put a dash before `podSelector`. A second list item turns AND into OR.
>
> Do not leave out the `podSelector`. A namespace selector alone admits `drifter` too.
>
> Do not label the namespace yourself. The `kubernetes.io/metadata.name` label already exists on every namespace.
