# Cilium Network Policies And Layer 7 Rules

The Kubernetes NetworkPolicy API works on layers 3 and 4: pods, namespaces, IP address ranges and ports. It cannot name an HTTP method or path, a host name outside the cluster, the node a pod runs on or the API server. It also cannot hold a rule that covers every namespace or that wins over every other rule. Cilium, the network plugin in your playground, adds its own policy kinds that can do all of this.

The CiliumNetworkPolicy is a namespaced custom resource in the API group `cilium.io/v2`. The CiliumClusterwideNetworkPolicy has the same fields but no namespace, so it applies to the whole cluster. The Cilium agent on each node enforces both kinds, together with any standard NetworkPolicy.

## What you will learn

After this module, you can:

- write a CiliumNetworkPolicy with `endpointSelector`, `ingress`, `egress` and `toPorts`, and select pods of another namespace;
- use the entities `world`, `cluster`, `host`, `remote-node`, `kube-apiserver` and `all`, and CIDR rules for outside addresses;
- write `ingressDeny` and `egressDeny` rules and explain why a deny rule wins over every allow rule;
- write a CiliumClusterwideNetworkPolicy that protects one namespace;
- allow single HTTP methods and paths with a layer 7 rule, and tell an HTTP 403 denial from a dropped connection;
- allow egress to a DNS name with `toFQDNs` and a DNS rule, and read what the DNS proxy learned.

## Before you start

You should know the NetworkPolicy API, labels and selectors, and the commands `kubectl apply` and `kubectl exec`.

## Your playground

Your playground is a two-node `kind` cluster that runs Kubernetes v1.37, with Cilium 1.21.0-pre.4 as the network plugin. The cluster already runs these objects:

| Namespace | Object | What it is |
| --- | --- | --- |
| `starfleet` | `probe` Deployment and `probe` Service | A small HTTP server (podinfo) on port 9898, label `app: probe` |
| `starfleet` | `shuttle` pod | A client pod with `curl` and `nslookup`, label `app: shuttle` |
| `outpost` | `drifter` pod | A client pod with `curl` and `nslookup`, label `app: drifter`, in another namespace |

No policy exists at the start. Start your playground now and keep it running while you read:

<!-- astrona:playground -->

Check that both clients reach the server:

```sh
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
kubectl -n outpost exec drifter -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

Both commands print `200`.

## Words used in this module

- **Endpoint** is Cilium's name for a pod that Cilium manages. Each endpoint has a numeric id on its node.
- **Identity** is a number that Cilium gives to each set of labels. Policies compare identities, not pod addresses.
- **Entity** is a named group of peers that Cilium knows without labels, such as `world` or `host`.
- **Layer 7 rule** is a rule that reads the application protocol, for example the method and path of an HTTP request.
- **FQDN** (fully qualified domain name) is a complete DNS name such as `example.com`.

## Quick reference

| Field | What it does |
| --- | --- |
| `endpointSelector` | Chooses the protected pods, like `podSelector` |
| `ingress`, `egress` | Allow rules |
| `ingressDeny`, `egressDeny` | Deny rules that win over every allow rule |
| `fromEndpoints`, `toEndpoints` | Peers by label |
| `fromEntities`, `toEntities` | Peers by entity |
| `fromCIDR`, `toCIDR`, `toCIDRSet` | Peers by address range outside the cluster |
| `toFQDNs` | Peers by DNS name |
| `toPorts[].rules.http`, `toPorts[].rules.dns` | Layer 7 rules for HTTP and DNS |

## Common pitfalls

> [!WARNING]
> - **Writing `podSelector` in a Cilium policy.** The field is `endpointSelector`, and peers use `fromEndpoints` and `toEndpoints`.
> - **Forgetting that a layer 7 rule applies only to the ports listed next to it.** It sits inside a `toPorts` entry.
> - **Reading an HTTP `403` as a dropped packet.** A layer 7 denial answers at once; a drop gives no answer.
