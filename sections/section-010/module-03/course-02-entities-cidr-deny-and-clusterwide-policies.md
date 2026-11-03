---
draft: true
exam_objectives:
- Securing Traffic with Network Policies
---
# Entities, CIDR, Deny Rules And Clusterwide Policies

Some peers are not pods that a label can name: the node itself, the Kubernetes API server and addresses outside the cluster. Some rules must also hold for every namespace and must win over any allow rule. Cilium has fields for both needs, and this part explains them.

## Entities

An entity is a named group of peers that Cilium knows without labels. The entities used most often are these.

- `world` is every address outside the cluster.
- `cluster` is every endpoint inside the cluster, including nodes.
- `host` is the node on which the pod runs.
- `remote-node` is any other node of the cluster.
- `kube-apiserver` is the Kubernetes API server.
- `all` is everything.

A rule uses `fromEntities` for ingress and `toEntities` for egress. Save this egress rule as `ciliumnetworkpolicy-shuttle-egress.yaml`. It lets `shuttle` reach only the API server:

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
```

<!-- astrona:playground:renew -->

Apply it and try to reach the `probe` Service.

```sh
kubectl apply -f ciliumnetworkpolicy-shuttle-egress.yaml
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

The request prints `000`. The policy has an `egress` section, so egress is isolated for `shuttle`, and the only allowed destination is the API server. The name lookup also fails, because DNS traffic is not allowed. Delete the policy before you continue.

```sh
kubectl -n starfleet delete cnp shuttle-api-only
```

## CIDR rules

Use `toCIDR` or `toCIDRSet` for address ranges outside the cluster. `toCIDRSet` accepts an `except` list that removes sub-ranges.

```yaml
egress:
- toCIDRSet:
  - cidr: 10.0.0.0/8
    except:
    - 10.96.0.0/12
```

Pod and Service addresses inside the cluster are identities in Cilium, so use endpoint and entity rules for them and keep CIDR rules for outside addresses.

## Deny rules

The fields `ingressDeny` and `egressDeny` hold rules that block traffic. A deny rule wins over every allow rule, in any policy. A policy that has only deny rules does not isolate the pod: all traffic that no deny rule names stays allowed.

## Clusterwide policies

A CiliumClusterwideNetworkPolicy has no namespace. Its `endpointSelector` selects pods in all namespaces, and it can use namespace labels in the selector. Save this as `ciliumclusterwidenetworkpolicy-block-outpost.yaml`. It blocks traffic from the `outpost` namespace to the `starfleet` namespace:

```yaml
apiVersion: cilium.io/v2
kind: CiliumClusterwideNetworkPolicy
metadata:
  name: block-outpost-to-starfleet
spec:
  endpointSelector:
    matchLabels:
      k8s:io.kubernetes.pod.namespace: starfleet
  ingressDeny:
  - fromEndpoints:
    - matchLabels:
        k8s:io.kubernetes.pod.namespace: outpost
```

```sh
kubectl apply -f ciliumclusterwidenetworkpolicy-block-outpost.yaml
kubectl -n outpost exec drifter -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

The `drifter` request prints `000`, and the `shuttle` request still prints `200`. No allow policy exists, so every other connection to the namespace stays open. Remove the policy when you finish.

```sh
kubectl delete ccnp block-outpost-to-starfleet
```

## What you know now

Entities name groups of peers such as `world`, `host` and `kube-apiserver`. CIDR rules describe outside addresses. Deny rules win over allow rules and do not isolate a pod by themselves. A clusterwide policy has no namespace and applies to every namespace.

## Common pitfalls

> [!WARNING]
> - **Closing egress and forgetting DNS.** Any egress section isolates egress, and name lookups stop.
> - **Using CIDR rules for pod addresses.** Use endpoint selectors, because pod addresses change.
> - **Leaving a clusterwide deny in place after a test.** It affects every namespace.
