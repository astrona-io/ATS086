# Edge Cases And Cluster-Wide Policies

The NetworkPolicy API is small, and most of it fits on one page. The parts that cause surprises sit at its edges: what happens while a pod starts, what a pod on the host network is, whether a running connection survives a new policy, and how a rule names a range of ports, a port name or an address range with holes in it.

This module walks those edges. It then lists what NetworkPolicy cannot do at all, names the tool that fills each gap, and introduces ClusterNetworkPolicy, the newer API for rules that a cluster administrator writes once for every namespace.

## What you will learn

After this module, you can:

- explain why a new pod can start before its policies apply, and how to make the pod resilient to that;
- explain how a network plugin treats pods on the host network, and why the result is not defined;
- describe what Kubernetes promises, and does not promise, about existing connections when a policy changes;
- write a port range with `endPort`, a named port and an `ipBlock` with `except`, and state the rules for each;
- list what NetworkPolicy cannot do, and name the tool that fills each gap;
- describe how the Admin and Baseline tiers of ClusterNetworkPolicy combine with NetworkPolicy, and what replaced AdminNetworkPolicy and BaselineAdminNetworkPolicy.

## How the module is laid out

You start with **Pod Lifecycle, Host Network And Existing Connections**, which covers the timing and the undefined cases of the API. **Port Ranges, Named Ports And IP Exceptions** then writes one egress policy that uses all three. **What NetworkPolicy Cannot Do** lists the gaps of the API and what fills each one. **Cluster-Wide Rules With ClusterNetworkPolicy** closes the module with the tiered API for cluster administrators.

A lab follows the hands-on page on ports and address exceptions, so you can practise the skill right away.

## Before you start

You should know how a NetworkPolicy isolates pods, how peers combine with AND and OR, and how an egress policy keeps DNS working.

## Your playground

Your playground is a two-node `kind` cluster that runs Kubernetes v1.37, with Cilium 1.21.0-pre.4 as the network plugin. The cluster already runs these objects:

| Namespace | Object | What it is |
| --- | --- | --- |
| `starfleet` | `probe` Deployment and `probe` Service | podinfo with the container ports `http` (TCP 9898), `http-metrics` (TCP 9797) and `grpc` (TCP 9999); the Service publishes 9898 |
| `starfleet` | `ledger` Deployment and `ledger` Service | A second podinfo server with the same three ports |
| `starfleet` | `shuttle` pod | A client pod with `curl`, label `app: shuttle` |
| `outpost` | `drifter` pod | A client pod with `curl`, label `app: drifter`, in another namespace |

No policy exists at the start. `kubectl` already points at the playground cluster. Start your playground now and keep it running while you read:

<!-- astrona:playground -->

Print the pod addresses and the named ports before you read on. Some requests in this module go straight to a pod address, because the Services publish only port 9898.

```sh
kubectl -n starfleet get pods -o wide --show-labels
kubectl -n starfleet get pod -l app=ledger -o jsonpath='{.items[0].spec.containers[0].ports}'
```
