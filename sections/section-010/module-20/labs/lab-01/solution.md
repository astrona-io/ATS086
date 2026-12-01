# Limit Egress And Keep DNS Working — Solution

You solve this lab with one egress NetworkPolicy. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: look at the starting state

Check the labels of the pods and of CoreDNS:

```sh
kubectl -n starfleet-086-010-02-01 get pods --show-labels
kubectl -n kube-system get pods -l k8s-app=kube-dns
kubectl get namespace kube-system --show-labels
```

The `kube-system` namespace carries `kubernetes.io/metadata.name: kube-system`. Kubernetes sets this label on every namespace, and nobody can change it, so it is a safe way to select a namespace by name.

## Step 2: write the egress policy (checks `egress-policy-isolates-shuttle`, `shuttle-reaches-probe`, `shuttle-blocked-from-ledger` and `dns-rule-present`)

The policy selects `shuttle` and lists only `Egress` in `policyTypes`. From then on, `shuttle` can open only the connections an egress rule allows. The first rule allows TCP 9898 to the `probe` pods. The second rule allows port 53 to CoreDNS: its `namespaceSelector` and `podSelector` sit in the same list item, so both must match.

`shuttle` reaches `probe` through its Service name. Without the DNS rule the name lookup fails, and the request never starts.

Save this as `networkpolicy-shuttle-egress.yaml`:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: shuttle-egress
  namespace: starfleet-086-010-02-01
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

## Step 3: test the result

```sh
kubectl -n starfleet-086-010-02-01 exec shuttle -- curl -s -m 3 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-010-02-01:9898/healthz
kubectl -n starfleet-086-010-02-01 exec shuttle -- curl -s -m 3 -o /dev/null -w '%{http_code}\n' http://ledger.starfleet-086-010-02-01:9898/healthz
kubectl -n starfleet-086-010-02-01 exec shuttle -- nslookup kubernetes.default.svc.cluster.local
```

The first command prints `200`. The second prints `000` after three seconds and exits with code 28, a timeout. The lookup prints the address of the `kubernetes` Service.

## Step 4: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> Do not forget DNS. Once a pod is isolated for egress, name lookups fail unless a rule allows port 53, and every request by Service name fails with them.
>
> Do not allow only UDP 53. DNS falls back to TCP for large answers.
>
> Do not split `namespaceSelector` and `podSelector` into two list items. Two items mean OR: the rule would then allow any pod in `kube-system`, or any pod labelled `k8s-app: kube-dns` in `starfleet-086-010-02-01`.
>
> Do not use `podSelector: {}` for the policy. It also isolates `probe` and `ledger` for egress.
