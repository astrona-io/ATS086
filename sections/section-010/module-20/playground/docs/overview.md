---
exam_objectives:
- Securing Traffic with Network Policies
---
# Playground Guide: Peers, Egress And DNS

Work in a shell on your own computer. `kubectl`, the Kubernetes command-line tool, normally already points at the playground cluster after the playground starts. A kubeconfig is the file that tells `kubectl` which cluster to use and which credentials to send. To be sure that you work on the playground and not on another cluster, select the playground's kubeconfig and check the context:

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-playground-010-02)"
test "$(kubectl config current-context)" = "kind-astro-ats-086-playground-010-02" || exit 1
```

The `test` line stops the shell when the context belongs to another cluster. Keep this shell open while you work through the pages of the module.

## Look at the starting state

This playground is a two-node `kind` cluster with Cilium 1.21.0-pre.4, which enforces NetworkPolicy. The `starfleet` namespace runs the `probe` and `ledger` pods (podinfo on the container port named `http`, TCP 9898) behind Services of the same names, and the `shuttle` client pod. The `outpost` namespace runs the `drifter` client pod. Both clients contain `curl` and `nslookup`.

```sh
kubectl get namespace --show-labels
kubectl -n starfleet get pods --show-labels
kubectl -n outpost get pods --show-labels
```

Every namespace carries the label `kubernetes.io/metadata.name` with its own name.

## Allow one namespace into probe

Save this as `networkpolicy-probe-from-outpost.yaml`:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: probe-from-outpost
  namespace: starfleet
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
          kubernetes.io/metadata.name: outpost
      podSelector:
        matchLabels:
          app: drifter
    ports:
    - protocol: TCP
      port: 9898
```

Apply it:

```sh
kubectl apply -f networkpolicy-probe-from-outpost.yaml
kubectl -n outpost exec drifter -- curl -s -m 3 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
kubectl -n starfleet exec shuttle -- curl -s -m 3 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

`drifter` prints `200`. `shuttle` prints `000`: the single peer needs both selectors to match, and `shuttle` is not in `outpost`.

## Limit egress and keep DNS working

Save this as `networkpolicy-shuttle-egress.yaml`:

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
          app: ledger
    ports:
    - protocol: TCP
      port: 9898
```

Apply it, and try a request by name:

```sh
kubectl apply -f networkpolicy-shuttle-egress.yaml
kubectl -n starfleet exec shuttle -- curl -s -m 3 -o /dev/null -w '%{http_code}\n' http://ledger.starfleet:9898/healthz
kubectl -n starfleet exec shuttle -- nslookup ledger.starfleet.svc.cluster.local
```

The request fails because the name lookup fails: egress to CoreDNS is not allowed. Add a DNS rule to the `egress` list of the file:

```yaml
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

Apply the file again:

```sh
kubectl apply -f networkpolicy-shuttle-egress.yaml
```

## Check the result

```sh
kubectl -n starfleet exec shuttle -- curl -s -m 3 -o /dev/null -w '%{http_code}\n' http://ledger.starfleet:9898/healthz
kubectl -n starfleet exec shuttle -- curl -s -m 3 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

The first command prints `200`. The second prints `000`: `shuttle` may not send to `probe`. A timeout means that Cilium dropped the packets: `curl` prints `000` and exits with code 28. An error such as a missing pod, a failed name lookup or a refused connection does not prove that a policy works.

## Common pitfalls

> [!WARNING]
> A dash in front of `podSelector` turns one peer into two, and AND becomes OR. Once a pod is isolated for egress, name lookups fail unless a rule allows port 53 over UDP and TCP.
