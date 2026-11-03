# Restrict Egress To A Port And DNS: Solution

Connect to the cluster first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-lab-010-02-01)"
```

## Step 1: Check the starting state

Both Services answer before any policy exists.

```sh
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://ledger.starfleet:9898/healthz
```

## Step 2: Write the egress policy

The top-level `podSelector` selects the sender. The first egress item allows the `probe` pods on TCP 9898. The second item allows the DNS pods: one item with a `namespaceSelector` and a `podSelector` combines them with AND. Save this as `shuttle-egress.yaml`:

```yaml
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
kubectl apply -f shuttle-egress.yaml
```

## Step 3: Check both destinations

```sh
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://ledger.starfleet:9898/healthz
```

The first command must print 200. The second must print 000 after the timeout. Submit with `astrona submit -c sections/section-010/module-02/labs/lab-01`, then remove the environment with `astrona destroy ats-086-lab-010-02-01`.

## Common pitfalls

> [!WARNING]
> If the request to `probe` fails after you apply the policy, check the DNS item first. Without it the name `probe.starfleet` does not resolve, and the failure looks like a blocked connection.
