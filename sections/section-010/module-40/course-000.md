# Observing And Troubleshooting Policy

A policy that blocks the wrong traffic is as bad as a policy that blocks nothing, and a timeout does not tell you which one you have. Cilium records every policy decision and lets you read those records. This module teaches you to read them: the state of each pod, the flows that Hubble shows on the command line and in a web page, the monitor and the audit mode. It ends with a fixed method for finding a fault.

## What you will learn

After this module, you can:

- explain the enforcement modes `default`, `always` and `never`, and change the mode of a cluster;
- read the endpoint list and the identities that Cilium gives to pods;
- find dropped flows with `hubble observe` and its filters `--verdict`, `--from-pod`, `--to-pod`, `--type policy-verdict` and `-o json`;
- read the same flows in the Hubble UI;
- test a policy in audit mode before it drops anything;
- follow a fixed order of checks to find a wrong port, a wrong label or a missing DNS rule.

## Before you start

You should know NetworkPolicy, CiliumNetworkPolicy and the commands `kubectl apply` and `kubectl exec`.

## Your playground

Your playground is a two-node `kind` cluster that runs Kubernetes v1.37, with Cilium 1.21.0-pre.4 as the network plugin. Hubble, the observability layer of Cilium, runs inside every Cilium agent and records the flows between pods with the policy verdict of each flow. Hubble Relay collects the flows of all nodes, and Hubble UI shows them in a browser tab. The cluster already runs these objects:

| Namespace | Object | What it is |
| --- | --- | --- |
| `starfleet` | `probe` Deployment and `probe` Service | A small HTTP server (podinfo) on port 9898, label `app: probe` |
| `starfleet` | `shuttle` pod | A client pod with `curl`, label `app: shuttle` |
| `outpost` | `drifter` pod | A client pod with `curl`, label `app: drifter`, in another namespace |

No policy exists at the start. Start your playground now and keep it running while you read:

<!-- astrona:playground -->

Check that the agents run and that Hubble is on:

```sh
kubectl -n kube-system get pods -l k8s-app=cilium -o wide
kubectl -n kube-system get deployment hubble-relay hubble-ui
```

The first command lists one agent per node. The second shows both Deployments ready.

## Words used in this module

- **Endpoint** is Cilium's record of a pod it manages, with a numeric id on its node.
- **Identity** is a number that Cilium gives to each set of labels. Policy rules compare identities, not addresses.
- **Flow** is one observed packet or connection attempt, with a source, a destination and a verdict.
- **Verdict** is the decision for a flow, such as `FORWARDED`, `DROPPED` or `AUDIT`.
- **Audit mode** checks traffic against the policy, forwards what the policy would drop and records it as `AUDIT`.

## Common pitfalls

> [!WARNING]
> - **Looking for a drop on the wrong node.** An ingress drop is recorded by the agent on the node of the destination pod.
> - **Trusting `kubectl get networkpolicy` alone.** It shows the object, not the decision.
> - **Leaving audit mode on after a test.** The policy then drops nothing.
