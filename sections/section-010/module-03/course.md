---
draft: true
exam_objectives:
- Securing Traffic with Network Policies
---
# Cilium Network Policies And Layer 7 Rules

The Kubernetes NetworkPolicy API works on layers 3 and 4: pods, namespaces, IP ranges and ports. It cannot express an HTTP method, an HTTP path, a host name outside the cluster or a rule for the whole cluster. Cilium, the network plugin in the playground, adds its own policy kinds that can. This module teaches those kinds and the cases in which the standard API is not enough.

The CiliumNetworkPolicy is a namespaced custom resource in the API group `cilium.io/v2`. The CiliumClusterwideNetworkPolicy has the same fields but no namespace, so it applies to the whole cluster. Both are enforced by the Cilium agent, in the same way as a NetworkPolicy.

## Learning objectives

After this module you can:

- Write a CiliumNetworkPolicy with `endpointSelector`, `ingress`, `egress` and `toPorts`.
- Use entities and CIDR rules to describe the host, the world and the API server.
- Write a deny rule and explain how it differs from an allow rule.
- Allow single HTTP methods and paths with a layer 7 rule.
- Tell a layer 7 denial (HTTP 403) from a layer 4 drop (timeout).
- Allow egress to a DNS name with a `toFQDNs` rule.

## Before you start

You need to know the NetworkPolicy API, labels and `kubectl exec`. The playground is the same two-node kind cluster with Cilium 1.20.2 as before:

| Namespace | Object | What it is |
| --- | --- | --- |
| `starfleet` | Deployment `probe` and Service `probe` | A small HTTP server (podinfo) on port 9898 |
| `starfleet` | Pod `shuttle` | A client pod with `curl` |
| `outpost` | Pod `drifter` | A client pod with `curl`, in another namespace |

No policy exists at the start. Launch the playground:

<!-- astrona:playground -->

Check that both clients reach the server.

```sh
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
kubectl -n outpost exec drifter -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

Both commands print `200`.

## How the module is organised

The first part explains the structure of a CiliumNetworkPolicy. The second part covers entities, CIDR rules, deny rules and cluster-wide policies. The third part adds layer 7 HTTP rules, and a graded lab follows it. The fourth part covers DNS names in egress rules. A summary closes the module.

## Words used in this module

- **Endpoint** is Cilium's name for a pod network interface that Cilium manages.
- **Entity** is a named group of sources or destinations, such as `world` or `host`.
- **Layer 7 rule** is a rule that reads the application protocol, for example the HTTP method and path.
- **FQDN** (fully qualified domain name) is a complete DNS name such as `example.com`.

## Quick reference

| Field | What it does |
| --- | --- |
| `endpointSelector` | Chooses the protected pods, like `podSelector` |
| `ingress`, `egress` | Allow rules |
| `ingressDeny`, `egressDeny` | Deny rules that win over allow rules |
| `fromEndpoints`, `toEndpoints` | Peers by label |
| `fromEntities`, `toEntities` | Peers by entity |
| `toCIDR`, `toCIDRSet` | Peers by address range |
| `toFQDNs` | Peers by DNS name |
| `toPorts[].rules` | Layer 7 rules |

## Common pitfalls

> [!WARNING]
> - Using `podSelector` in a Cilium policy. The field is `endpointSelector`.
> - Forgetting that a layer 7 rule applies only to the ports listed next to it.
> - Reading an HTTP `403` as a layer 4 drop. The two fail in different ways.
