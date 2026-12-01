# Entities, CIDR, Deny Rules And Clusterwide Policies

Some peers are not pods that a label can name: the node itself, the Kubernetes API server and addresses outside the cluster. Some rules must also hold for every namespace and must win over any allow rule. Cilium has fields for both needs, and this page explains them.

## Entities

An entity is a named group of peers that Cilium knows without labels. A rule uses `fromEntities` for ingress and `toEntities` for egress.

| Entity | What it contains |
| --- | --- |
| `world` | Every address outside the cluster, the same as the range `0.0.0.0/0` |
| `host` | The node on which the selected pod runs, including pods that use the host network |
| `remote-node` | Every other node of the cluster |
| `kube-apiserver` | The Kubernetes API server, wherever it runs |
| `cluster` | Every pod and node of this cluster: it includes `host`, `remote-node` and `kube-apiserver` |
| `all` | Everything: `cluster` plus `world` |

Use an entity, not an address range, for the API server and the nodes. Cilium does not match the addresses of nodes and of the pods it manages against CIDR rules, because it knows them by identity.

This policy lets `shuttle` reach the API server and the kubelet on its own node, and nothing else. Save it as `ciliumnetworkpolicy-shuttle-api-only.yaml`:

```yaml
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: shuttle-api-only
  namespace: starfleet
spec:
  endpointSelector:
    matchLabels:
      app: shuttle
  egress:
  - toEntities:
    - kube-apiserver
  - toEntities:
    - host
    toPorts:
    - ports:
      - port: "10250"
        protocol: TCP
```

Apply it and try the `probe` Service:

```sh
kubectl apply -f ciliumnetworkpolicy-shuttle-api-only.yaml
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

The request prints `000`: curl never gets an address for the name, because the DNS query is dropped. The policy has an `egress` section, so `shuttle` is in default deny for egress, and no rule allows DNS. Delete the policy before you continue:

```sh
kubectl delete -f ciliumnetworkpolicy-shuttle-api-only.yaml
```

## CIDR rules

Use `toCIDR` or `toCIDRSet` for address ranges outside the cluster, and `fromCIDR` or `fromCIDRSet` for ingress. `toCIDRSet` accepts an `except` list that removes smaller ranges:

```yaml
egress:
- toCIDRSet:
  - cidr: 192.0.2.0/24
    except:
    - 192.0.2.128/25
```

Pod addresses change when pods restart, so name pods with `toEndpoints` and keep CIDR rules for outside addresses.

## Deny rules

The fields `ingressDeny` and `egressDeny` hold rules that drop traffic. They use the same peer fields as allow rules, such as `fromEndpoints`, `toEntities`, `toCIDR` and `toPorts`. Deny rules cannot hold layer 7 rules or `toFQDNs`.

Two facts decide how deny rules behave:

- **A deny rule wins.** When any policy denies a connection, no allow rule in any policy can open it again.
- **A deny section also turns on default deny.** A policy with an `ingressDeny` section puts the selected pods into default deny for ingress, just like an `ingress` section. A policy with only deny rules therefore blocks everything for that direction, unless an allow rule elsewhere opens it. To deny one peer and keep the rest open, add an allow rule, such as one for the `cluster` entity.

![Diagram: the policy starfleet-lockdown checks its ingressDeny rule for outpost first; shuttle matches only the allow rule for the cluster entity and is forwarded, drifter matches both and the deny rule wins, and a source that matches no rule is dropped](images/deny-wins.svg)

## Clusterwide policies

A CiliumClusterwideNetworkPolicy has no namespace. Its `endpointSelector` sees pods in every namespace, so name the namespace with the label `io.kubernetes.pod.namespace`. An empty selector would select every pod in the cluster, including the DNS server in `kube-system`. The short name of the resource is `ccnp`.

This policy protects the `starfleet` namespace. It blocks every pod of `outpost`, keeps the rest of the cluster allowed, and blocks egress to addresses outside the cluster. Save it as `ciliumclusterwidenetworkpolicy-starfleet-lockdown.yaml`:

```yaml
apiVersion: cilium.io/v2
kind: CiliumClusterwideNetworkPolicy
metadata:
  name: starfleet-lockdown
spec:
  endpointSelector:
    matchLabels:
      k8s:io.kubernetes.pod.namespace: starfleet
  ingressDeny:
  - fromEndpoints:
    - matchLabels:
        k8s:io.kubernetes.pod.namespace: outpost
  ingress:
  - fromEntities:
    - cluster
  egressDeny:
  - toEntities:
    - world
  egress:
  - toEntities:
    - all
```

Apply it and test three paths:

```sh
kubectl apply -f ciliumclusterwidenetworkpolicy-starfleet-lockdown.yaml
kubectl -n outpost exec drifter -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://1.1.1.1/
```

The `drifter` request prints `000` with exit code 28: `drifter` is part of `cluster`, but the deny rule wins. The first `shuttle` request prints `200`. The last prints `000` with exit code 28, because the `egressDeny` rule drops traffic to the world, even though `all` is allowed. Remove the policy when you finish:

```sh
kubectl delete -f ciliumclusterwidenetworkpolicy-starfleet-lockdown.yaml
```

## What you know now

Entities name groups of peers such as `world`, `host`, `kube-apiserver` and `cluster`. CIDR rules describe addresses outside the cluster. A deny rule wins over every allow rule, and a deny section puts the selected pods into default deny like an allow section. A clusterwide policy has no namespace, so it must select pods by their namespace label.

## Common pitfalls

> [!WARNING]
> - **Closing egress and forgetting DNS.** Any egress section puts the pod into default deny for egress, and name lookups stop.
> - **Writing a policy with only `ingressDeny` and expecting the rest to stay open.** Add an allow rule for the traffic you keep.
> - **Denying `cluster` or `all`.** A deny rule wins, so the pods lose DNS and every connection inside the cluster.
> - **Using an empty `endpointSelector` in a clusterwide policy.** It selects every pod in the cluster.
