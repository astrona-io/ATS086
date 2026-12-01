# Common Namespace Patterns

Most clusters use the same few policy shapes again and again. Knowing them saves time and avoids mistakes, because each shape solves a problem that every multi-team cluster has. This page shows four patterns: same-namespace only, a shared monitoring namespace, access to the cluster DNS and access to the Kubernetes API server.

## Allow only the same namespace

The first pattern keeps a namespace private. Every pod in `starfleet` accepts connections from pods of `starfleet` only. The rule uses an empty `podSelector` as the peer. An empty selector in a `from` entry matches every pod of the namespace of the policy.

Save this as `allow-same-namespace.yaml`:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-same-namespace
  namespace: starfleet
spec:
  podSelector: {}
  policyTypes:
  - Ingress
  ingress:
  - from:
    - podSelector: {}
```

Apply it:

```sh
kubectl apply -f allow-same-namespace.yaml
```

Then test from both clients:

```sh
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
kubectl -n outpost exec drifter -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

The first request prints `200`. The second prints `000`, because `drifter` runs in another namespace. A policy that selects every pod and allows only its own namespace is a common first policy for a team namespace.

## Allow one shared namespace

The second pattern opens the namespace to a shared service in another namespace, for example a monitoring system that scrapes metrics. The rule names the namespace with the label that the API server sets on every namespace, and it narrows the access to one port.

This policy assumes a namespace called `monitoring`. It is valid even when the namespace does not exist yet.

Save this as `allow-monitoring.yaml`:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-monitoring
  namespace: starfleet
spec:
  podSelector: {}
  policyTypes:
  - Ingress
  ingress:
  - from:
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: monitoring
    ports:
    - protocol: TCP
      port: 9797
```

Apply it:

```sh
kubectl apply -f allow-monitoring.yaml
```

Policies add up, so the namespace now accepts its own pods on every port, and the `monitoring` namespace on port 9797 only.

## Keep DNS working when egress is closed

The third pattern belongs to every policy that closes egress. Pods must resolve Service names, and the resolver is CoreDNS, which runs in `kube-system` with the label `k8s-app: kube-dns`. The rule needs both UDP and TCP on port 53.

Save this as `allow-dns-egress.yaml`:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-dns-egress
  namespace: starfleet
spec:
  podSelector: {}
  policyTypes:
  - Egress
  egress:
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

The two selectors sit in one list entry, so they combine with AND: the pods must be in `kube-system` and carry the DNS label. Applying this policy by itself already isolates egress for every pod in `starfleet`, so only DNS leaves the namespace after it is applied. A policy that allows DNS is therefore always paired with allow rules for the real traffic.

Apply it:

```sh
kubectl apply -f allow-dns-egress.yaml
```

Then look up a name and send a request:

```sh
kubectl -n starfleet exec shuttle -- nslookup probe.starfleet.svc.cluster.local
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

The name lookup works, but the HTTP request now fails with `000`, because egress to the `probe` pods is no longer allowed. This is the cost of closing egress, and the next pattern shows how to add the missing allowance.

## Allow egress to one service in the same namespace

This policy lets pods with the label `app: shuttle` connect to pods with the label `app: probe` on port 9898.

Save this as `allow-egress-to-probe.yaml`:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-egress-to-probe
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
```

Apply it:

```sh
kubectl apply -f allow-egress-to-probe.yaml
```

Then send the request again:

```sh
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

The request prints `200` again. Egress and ingress are separate decisions: this connection needed an egress rule on `shuttle` and an ingress rule on `probe`, and both exist now.

## The API server

Pods that call the Kubernetes API server, for example operators, need an egress rule for it. A selector cannot match the API server, because it does not run as a pod that the policy can select by label. The plugin translates the address of the Service `kubernetes` to the addresses of its endpoints before it checks the policy, so a rule must name those endpoint addresses, not the Service address. Print them:

```sh
kubectl get endpointslices -n default -l kubernetes.io/service-name=kubernetes
```

The endpoint addresses are node addresses, on port 6443 in a `kind` cluster. Whether an `ipBlock` can match a node address depends on the plugin. Cilium does not match cluster nodes with address ranges unless it is configured to do so, and offers the `kube-apiserver` entity in its own policy kind instead.

## What you know now

Four shapes cover most namespaces: an empty `podSelector` peer for the same namespace, a `namespaceSelector` on the namespace name for shared services, an egress rule for CoreDNS on port 53 over UDP and TCP, and narrow egress rules for the real destinations. Policies add up, so each shape is a separate object that you can read, review and delete on its own.

## Common pitfalls

> [!WARNING]
> Do not allow DNS with UDP only. Large answers use TCP, so open both protocols.
>
> Do not write the DNS peer as two list items. Then any pod in `kube-system` and any pod labelled `k8s-app: kube-dns` in any namespace match.
>
> Do not close egress without testing a real request. A name lookup that works proves DNS only.
