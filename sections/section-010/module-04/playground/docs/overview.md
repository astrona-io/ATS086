# Overview: Observing And Troubleshooting Policy (Playground)

This is a playground, not a lab. It starts a fresh two-node kind cluster (Kubernetes v1.35.0) with Cilium 1.20.2 as the network plugin, creates the example workloads, and waits. There is no task, no `astrona submit` and no pass or fail.

Connect to it first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-playground-010-04)"
```

## What is in the cluster

| Namespace | Object | What it is |
| --- | --- | --- |
| `starfleet` | Deployment `probe` and Service `probe` | A small HTTP server (podinfo) on port 9898 |
| `starfleet` | Pod `shuttle` | A client pod with `curl`, in the same namespace as `probe` |
| `outpost` | Pod `drifter` | A client pod with `curl`, in another namespace |

No policy exists at the start.

## Practice tasks

- Run `cilium-dbg endpoint list` in an agent pod and read the policy columns.
- Apply a default deny policy and watch the ingress column change.
- Run `hubble observe --verdict DROPPED` in the agent on the node of the `probe` pod while `shuttle` sends a request.
- Enable audit mode on the `probe` endpoint and read `AUDIT` flows.
- Create a policy with a wrong port and find the fault from the flow.

