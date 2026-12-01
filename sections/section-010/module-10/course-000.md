# The NetworkPolicy Model And Default Deny

By default, every pod in a Kubernetes cluster can send traffic to every other pod, in any namespace, on any port. The Kubernetes network model requires this. It is convenient for a new cluster, and it is a risk for a cluster that runs more than one application. A single compromised pod can then scan and connect to every other workload.

A NetworkPolicy is the Kubernetes object that limits this. It is a namespaced resource in the API group `networking.k8s.io/v1`. It selects a group of pods and lists the connections that those pods may accept (ingress) or may start (egress).

The central idea is simple, and it is easy to get wrong in practice: **a pod that no policy selects accepts all traffic; a pod that at least one policy selects accepts only the traffic that its policies allow.** All the rules in this module follow from that sentence.

## What you will learn

After this module, you can:

- explain which component enforces a NetworkPolicy and what happens when the network plugin does not support it;
- write the `podSelector`, `policyTypes`, `ingress` and `egress` fields of a policy and say what each one controls;
- explain why both ends of a connection must allow it, and why allow rules from several policies add together;
- create a default deny policy for ingress, for egress and for both directions, and an allow-all policy for one direction;
- allow one client to reach one server on one port, and verify that other clients still fail;
- tell a blocked connection from a refused one and from a broken Service by the way the client fails.

## How the module is laid out

You start with **What A NetworkPolicy Selects And Allows**, which explains who enforces a policy, the fields of a policy and what isolation means. **Default Deny And Allow Rules** then closes a namespace and opens one path through it. **Labels Decide Which Policy Applies** shows how a label edit moves a pod into or out of a policy. **Testing Allowed, Blocked And Refused** closes the module with a way to read every failed request.

A lab follows the hands-on page on default deny, so you can practise the skill right away.

## Before you start

You should know pods, labels, selectors, namespaces and Services, and the commands `kubectl get`, `kubectl apply` and `kubectl exec`.

## Your playground

Your playground is a two-node `kind` cluster that runs Kubernetes v1.37, with Cilium 1.21.0-pre.4 as the network plugin. Cilium is the component that enforces the policies you create. The cluster already runs these objects:

| Namespace | Object | What it is |
| --- | --- | --- |
| `starfleet` | `probe` Deployment and `probe` Service | A small HTTP server on port 9898, label `app: probe` |
| `starfleet` | `shuttle` pod | A client pod with `curl`, label `app: shuttle`, in the same namespace as `probe` |
| `outpost` | `drifter` pod | A client pod with `curl`, label `app: drifter`, in another namespace |

No NetworkPolicy exists at the start. `kubectl` already points at the playground cluster. Start your playground now and keep it running while you read:

<!-- astrona:playground -->

Check the starting state before you read on. Both clients should reach the server, because no policy exists yet.

```sh
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
kubectl -n outpost exec drifter -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

Both commands print `200`. The option `-m 5` limits each request to five seconds, and `-w` prints only the HTTP status code. You will use these two commands again and again to see the effect of each policy.
