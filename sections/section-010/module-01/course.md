---
draft: true
exam_objectives:
- Securing Traffic with Network Policies
---
# The NetworkPolicy Model And Default Deny

By default, every pod in a Kubernetes cluster can send traffic to every other pod, in any namespace, on any port. The Kubernetes network model requires this. It is convenient for a new cluster, and it is a risk for a cluster that runs more than one application. A single compromised pod can then scan and connect to every other workload.

A NetworkPolicy is the Kubernetes object that limits this. It is a namespaced resource in the API group `networking.k8s.io/v1`. It selects a group of pods and lists the connections that those pods may accept (ingress) or may start (egress). This module explains how a policy selects pods, what changes for a pod once a policy selects it, and how to build a namespace in which everything is denied unless a rule allows it.

The central idea is simple, and it is easy to get wrong in practice: **a pod that no policy selects accepts all traffic; a pod that at least one policy selects accepts only the traffic that its policies allow.** All the rules in this module follow from that sentence.

## Learning objectives

After this module you can:

- Explain which component enforces a NetworkPolicy and what happens when the network plugin does not support it.
- Write the `podSelector`, `policyTypes`, `ingress` and `egress` fields of a policy and say what each one controls.
- Explain why allow rules from several policies add together and why no rule can subtract.
- Create a default deny policy for ingress, for egress and for both directions.
- Allow one client to reach one server on one port, and verify that other clients still fail.
- Tell a blocked connection from a broken Service by the way the client fails.

## Before you start

You need to know pods, labels, selectors, namespaces and Services, and the commands `kubectl get`, `kubectl apply` and `kubectl exec`.

Your playground is a two-node kind cluster with Cilium 1.20.2 as the network plugin. Cilium is the component that enforces the policies you create. The cluster has these workloads:

| Namespace | Object | What it is |
| --- | --- | --- |
| `starfleet` | Deployment `probe` and Service `probe` | A small HTTP server on port 9898 |
| `starfleet` | Pod `shuttle` | A client pod with `curl`, in the same namespace as `probe` |
| `outpost` | Pod `drifter` | A client pod with `curl`, in another namespace |

No NetworkPolicy exists at the start. Launch the playground now and keep it running while you read the parts:

<!-- astrona:playground -->

Check the starting state before you read on. Both clients should reach the server, because no policy exists yet.

```sh
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
kubectl -n outpost exec drifter -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

Both commands print `200`. The option `-m 5` limits each request to five seconds, and `-w` prints only the HTTP status code. You will use these two commands again and again to see the effect of each policy.

## How the module is organised

The first two parts explain the model and build default deny policies with the narrow allow rules that open a path through them. A graded lab follows the second part. The third part shows how labels decide which policy applies, and the fourth part tests allowed, blocked and refused connections. A summary closes the module.

## Words used in this module

- **Ingress** is traffic that arrives at a selected pod. **Egress** is traffic that a selected pod sends.
- **Isolated** describes a pod for a direction (ingress or egress) once at least one policy selects it for that direction.
- **Network plugin** (CNI plugin, Container Network Interface plugin) is the software that connects pods to the network. Many plugins also enforce policies.
- **Selector** is a label query. A `podSelector` matches pods by label inside the namespace of the policy.
- **Default deny** is a policy that selects all pods of a namespace and has no allow rules for a direction.

- **Peer** is the other end of a connection: a group of pods, a group of namespaces or an IP address range.
- **Allow rule** is one entry in `ingress` or `egress`. A connection must match its peer and its port.
- **Stateful** means the network plugin tracks each connection and lets the reply packets through.

## Quick reference of the policy fields

| Field | Where | What it controls |
| --- | --- | --- |
| `spec.podSelector` | the policy | Which pods in the policy namespace the policy protects |
| `spec.policyTypes` | the policy | Which directions become isolated: `Ingress`, `Egress` or both |
| `spec.ingress[].from` | an ingress rule | Which peers may connect to the selected pods |
| `spec.egress[].to` | an egress rule | Which peers the selected pods may connect to |
| `ports[].port` and `protocol` | a rule | Which destination port and protocol match; without it all ports match |

## How to check your work

You can check a policy in three steps, and the parts of this module use them each time. First, read the object back with `kubectl get networkpolicy -n starfleet -o yaml` and confirm that the selectors say what you meant. Second, list the pods the `podSelector` matches with `kubectl get pods -n starfleet -l app=probe`, because a selector that matches no pod protects nothing. Third, send a real request from a client that must succeed and from a client that must fail.

Always run all three steps. A policy that looks right can still protect no pod, and a request that succeeds can come from a pod that was never blocked.

## What you will have built at the end

At the end of the module a namespace denies all ingress by default, and a single allow rule lets the `shuttle` pod reach the `probe` pods on TCP port 9898. A pod in another namespace, `drifter`, gets no answer. You will also have seen the three places where this kind of work goes wrong: a selector that matches no pods, a policy type that is missing, and a network plugin that does not enforce policies at all.

## Common pitfalls

- Creating a policy and testing from a pod that the policy does not select. The test passes because the pod is still open.
- Reading a timeout as a policy fault without checking that the Service has endpoints.
- Assuming that a policy in one namespace affects pods in another namespace. A policy applies only to pods in its own namespace.
