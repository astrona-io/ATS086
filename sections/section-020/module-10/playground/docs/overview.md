# Overview: Transparent Encryption With WireGuard (Playground)

This is a playground, not a lab. It starts a fresh two-node kind cluster (Kubernetes v1.35.0) with Cilium 1.20.2 as the network plugin, creates the example workloads, and waits. There is no task, no `astrona submit` and no pass or fail.

Connect to it first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-playground-020-01)"
```

## What is in the cluster

| Namespace | Object | What it is |
| --- | --- | --- |
| `starfleet` | Deployment `probe` and Service `probe` | A small HTTP server (podinfo) on port 9898 |
| `starfleet` | Pod `shuttle` | A client pod with `curl`, scheduled on a different node than `probe` |

Encryption is off at the start. WireGuard needs a kernel module on the machine that runs the container engine.

## Practice tasks

- Run `kubectl -n starfleet get pods -o wide` and confirm that the two pods run on different nodes.
- Run `kubectl -n kube-system exec ds/cilium -- cilium-dbg status | grep Encryption` and note the result before any change.
- Enable WireGuard with a Helm upgrade, wait for the agents and repeat the status command on every agent.
- Print the `network.cilium.io/wg-pub-key` annotation of each `CiliumNode`.
- Repeat the request from `shuttle` to `probe` and explain why the application behaves the same.
