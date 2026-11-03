---
draft: true
exam_objectives:
- Securing Traffic with Network Policies
---
# Selecting Peers And Ports

A default deny policy closes a namespace. The allow rules that open it again decide how much protection you keep. A rule that names too much, for example a whole namespace when one pod is enough, brings back the exposure that you wanted to remove. This module teaches the three kinds of peers, the exact meaning of a rule with several parts, the port fields, and the egress rules that a pod needs to keep resolving names.

The module has four parts. The first part covers peers: the pod selector, the namespace selector, the IP block and the way they combine inside one rule. The second part covers ports, port ranges, egress to the cluster DNS service and the limits of the NetworkPolicy API. The third part shows common namespace patterns, and the fourth part designs the policies of a multi-tier application.

## Learning objectives

After this module you can:

- Choose between a `podSelector`, a `namespaceSelector` and an `ipBlock` for a given peer.
- Explain the difference between two peers in one `from` entry and two separate `from` entries.
- Select a namespace by its automatic `kubernetes.io/metadata.name` label.
- Use `ipBlock` with `except` and explain where it is valid.
- Write a rule for a port, a range of ports with `endPort` and a named port.
- Write an egress policy that allows one backend and the cluster DNS service and nothing else.
- Name three things that a NetworkPolicy cannot express.

## Before you start

You need to know how a NetworkPolicy isolates pods, what an empty `podSelector` selects, and how allow rules add together.

Your playground is a two-node kind cluster with Cilium 1.20.2 as the network plugin. It holds these workloads:

| Namespace | Object | What it is |
| --- | --- | --- |
| `starfleet` | Deployment `probe` and Service `probe` | A small HTTP server on port 9898 |
| `starfleet` | Deployment `ledger` and Service `ledger` | A second HTTP server on port 9898 |
| `starfleet` | Pod `shuttle` | A client pod with `curl` |
| `outpost` | Pod `drifter` | A client pod with `curl` in another namespace |

No policy exists at the start. Launch the playground and keep it running while you read the parts:

<!-- astrona:playground -->

First, find the labels that the examples use. The namespace selector in this module relies on the automatic namespace label, so print it:

```sh
kubectl get namespace starfleet outpost kube-system --show-labels
```

Every namespace carries the label `kubernetes.io/metadata.name` with the name of the namespace as its value. Kubernetes sets it automatically, so you can select a namespace by name without labeling it first.

## Quick reference of peers

| Peer | Selects | Scope |
| --- | --- | --- |
| `podSelector` alone | Pods with matching labels | The namespace of the policy |
| `namespaceSelector` alone | All pods in matching namespaces | The matching namespaces |
| `namespaceSelector` and `podSelector` in one entry | Matching pods in matching namespaces | The matching namespaces |
| `ipBlock` | An IP address range in CIDR notation | Addresses, usually outside the cluster |

CIDR (Classless Inter-Domain Routing) notation writes an address range as an address and a prefix length, for example `10.0.0.0/8`.

## How the module is organised

The first part builds the peer rules, with the focus on the one detail that changes the meaning of a policy: whether two selectors sit in one list entry or in two. The second part adds ports and then closes egress for `shuttle` while keeping DNS working. A graded lab follows the second part. The third part shows common namespace patterns, and the fourth part designs the policies of a multi-tier application. A summary closes the module.

## What you will have built at the end

At the end of the module the `shuttle` pod can send traffic to the `probe` pods on TCP 9898 and to the cluster DNS service, and to nothing else. It cannot reach `ledger`, even though both are in the same namespace and both serve the same port. You will also be able to read a policy and say, for any given connection, which of its rules matches.

## How to work with the playground

The playground is a disposable cluster. Nothing you do in it affects another environment, and it is removed when you finish the module. This means you can make mistakes on purpose and learn from the result.

Work in this order:

1. Read the module text first, so that the terms are known before you type a command.
2. Connect `kubectl` to the playground cluster with the kubeconfig that Astrona prints for it.
3. Check the starting state before you change anything. Write down what you see, so that you can compare it later.
4. Make one change at a time. After each change, run the command that shows its effect.
5. Save every configuration to a file first, then apply the file. A saved file can be read again, changed and applied again.
6. When something does not work, read the object with `kubectl describe` and the events at the end of its output before you guess.

The playground has no task and no grading. A graded lab follows the module and uses a separate environment. In the lab, a validation script checks the result with the same kind of commands that you use here.

## Why the order matters

Network and security settings often fail silently. A policy that has a typo in a label still applies, and it selects nothing. A tunnel that is configured but blocked by a firewall still shows a correct configuration. For this reason, each part ends with a check that shows the effect of the change and not only the setting. Get used to proving the effect with a request, a status line or a log line, because a configuration file alone proves nothing.

## Common pitfalls

- Writing two selectors as two list entries when one entry was meant. The policy then allows more than intended.
- Closing egress without allowing DNS. The application then fails on every name lookup.
- Using an `ipBlock` for pod addresses. Pod IP addresses change, so select pods by label.
- Forgetting that a policy protects only the pods of its own namespace.
