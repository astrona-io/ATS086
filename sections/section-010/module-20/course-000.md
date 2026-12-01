# Selecting Peers And Ports

A default deny policy closes a namespace. The allow rules that open it again decide how much protection you keep. A rule that names too much, for example a whole namespace when one pod is enough, brings back the exposure that you wanted to remove.

This module teaches the three kinds of peers, the exact meaning of a rule with several parts, the port fields and the egress rules that a pod needs to keep resolving names. It ends with the shapes that most namespaces reuse and a method to design the policies of a whole application.

## What you will learn

After this module, you can:

- choose between a `podSelector`, a `namespaceSelector` and an `ipBlock` for a given peer;
- explain the difference between two selectors in one `from` item and two separate items;
- select one namespace by name, and several namespaces with one expression;
- write a port rule by number and by name, and explain what a named port refers to;
- write an egress policy that allows one backend and the cluster DNS service and nothing else;
- reuse the common namespace patterns and design one small policy per flow of an application.

## How the module is laid out

You start with **Peers: Pods, Namespaces And IP Blocks**, which covers the three peer types and how they combine. **Ports, Egress And DNS** then adds ports and closes the egress of a client while keeping name lookups working. **Common Namespace Patterns** shows the policy shapes that most namespaces need, and **Designing Policies For A Multi-Tier Application** closes the module with a method for a whole application.

A lab follows each hands-on page on egress, on namespace patterns and on policies for a multi-tier application, so you can practise the skill right away.

## Before you start

You should know how a NetworkPolicy isolates pods, what an empty `podSelector` selects, and how allow rules add together.

## Your playground

Your playground is a two-node `kind` cluster that runs Kubernetes v1.37, with Cilium 1.21.0-pre.4 as the network plugin. The cluster already runs these objects:

| Namespace | Object | What it is |
| --- | --- | --- |
| `starfleet` | `probe` Deployment and `probe` Service | A small HTTP server on port 9898, label `app: probe` |
| `starfleet` | `ledger` Deployment and `ledger` Service | A second HTTP server on port 9898, label `app: ledger` |
| `starfleet` | `shuttle` pod | A client pod with `curl`, label `app: shuttle` |
| `outpost` | `drifter` pod | A client pod with `curl`, label `app: drifter`, in another namespace |

No policy exists at the start. `kubectl` already points at the playground cluster. Start your playground now and keep it running while you read:

<!-- astrona:playground -->

First, find the labels that the examples use. The namespace selectors in this module rely on the automatic namespace label, so print it:

```sh
kubectl get namespace starfleet outpost kube-system --show-labels
```

Every namespace carries the label `kubernetes.io/metadata.name` with the name of the namespace as its value. Kubernetes sets it automatically, so you can select a namespace by name without labelling it first.
