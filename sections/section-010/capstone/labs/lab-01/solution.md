# Network Policy Capstone: Solution

Connect to the cluster first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-lab-010-cap)"
```

## Step 1: Plan the connections

List what must work: `shuttle` to `probe` on 9898 (with DNS), `auditor` to `probe` on 9898. Everything else, including `shuttle` to `ledger` and `drifter` to `probe`, stays blocked. Each connection needs a rule on the sender side only if the sender is isolated for egress, and a rule on the receiver side because every pod in `starfleet` is isolated for ingress.

## Step 2: Write the three policies

Save this as `policies.yaml`. The first policy closes both directions. The second policy opens ingress to `probe`: the first list item is `shuttle` in the same namespace, and the second list item holds a `namespaceSelector` and a `podSelector` together, so only `auditor` in `outpost` matches. The third policy opens the egress of `shuttle`.

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny-all
  namespace: starfleet
spec:
  podSelector: {}
  policyTypes:
  - Ingress
  - Egress
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: probe-ingress
  namespace: starfleet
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
          kubernetes.io/metadata.name: outpost
      podSelector:
        matchLabels:
          role: auditor
    ports:
    - protocol: TCP
      port: 9898
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: shuttle-egress
  namespace: starfleet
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
kubectl apply -f policies.yaml
```

## Step 3: Check every client

```sh
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
kubectl -n outpost exec auditor -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
kubectl -n outpost exec drifter -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://ledger.starfleet:9898/healthz
```

The first two commands must print 200. The last two must print 000 after the timeout. Submit with `astrona submit -c sections/section-010/capstone/labs/lab-01`, then remove the environment with `astrona destroy ats-086-lab-010-cap`.

## Common pitfalls

> [!WARNING]
> Putting the `podSelector` for `auditor` in its own list item allows every pod in the namespace `starfleet` with that label, and the `namespaceSelector` as its own item allows `drifter` as well. Keep both selectors in one item.
