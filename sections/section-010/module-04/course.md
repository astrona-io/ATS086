---
draft: true
exam_objectives:
- Securing Traffic with Network Policies
---
# Observing And Troubleshooting Policy

A policy that blocks the wrong traffic is as bad as a policy that blocks nothing, and a timeout does not say which. Cilium records every policy decision, and it lets you read those records. This module teaches how to look at the decisions: the state of each pod, the flows that Hubble shows, and the monitor and audit mode, and then a fixed method for finding a fault.

## Learning objectives

After this module you can:

- Explain the three policy enforcement modes and what each one does.
- Read the endpoint list and the identities that Cilium assigns to pods.
- Use `hubble observe` to find dropped flows and the reason for the drop.
- Use the monitor and the audit mode to see a policy decision before it takes effect.
- Follow a fixed method to find a wrong port, a wrong label or a missing DNS rule.

## Before you start

You need to know NetworkPolicy and the Cilium agent. The playground is the two-node kind cluster with Cilium 1.20.2, with Hubble switched on:

| Namespace | Object | What it is |
| --- | --- | --- |
| `starfleet` | Deployment `probe` and Service `probe` | A small HTTP server on port 9898 |
| `starfleet` | Pod `shuttle` | A client pod with `curl` |
| `outpost` | Pod `drifter` | A client pod with `curl` |

Hubble is the observability layer of Cilium. It records the flows between pods and the policy verdict of each flow. Launch the playground:

<!-- astrona:playground -->

Check that the agents run and that Hubble is on.

```sh
kubectl -n kube-system get pods -l k8s-app=cilium -o wide
kubectl -n kube-system exec ds/cilium -c cilium-agent -- cilium-dbg status | grep -i hubble
```

The first command lists one agent per node. The second prints the Hubble line of the status.

## How the module is organised

The first part covers enforcement modes, endpoints and identities. The second part covers Hubble flows and verdicts. The third part covers the monitor, the audit mode and metrics. The fourth part gives a troubleshooting method, and a graded lab follows it. A summary closes the module.

## Words used in this module

- **Identity** is a number that Cilium gives to each set of labels. Policy rules compare identities, not addresses.
- **Verdict** is the decision for a flow: `FORWARDED`, `DROPPED` or `AUDIT`.
- **Flow** is one observed connection attempt, with a source, destination and verdict.
- **Audit mode** records what a policy would do and still allows the traffic.

## Common pitfalls

> [!WARNING]
> - Looking for a drop on the wrong node. An ingress drop is recorded on the node of the destination pod.
> - Trusting `kubectl get networkpolicy` alone. It shows the object, not the decision.
> - Leaving audit mode on after a test.
