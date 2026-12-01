---
exam_objectives:
- Implementing Node and Pod Level Encryption
---
# Overview: Transparent Encryption With WireGuard (Playground)

This is a playground, not a lab. It starts a fresh two-node kind cluster (Kubernetes v1.37) with Cilium 1.21.0-pre.4 as the network plugin, creates the example workloads, and waits. There is no task, no `astrona submit` and no pass or fail.

Connect to it first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-playground-020-01)"
```

## What is in the cluster

| Namespace | Object | What it is |
| --- | --- | --- |
| `starfleet` | Deployment `probe` and Service `probe` | A small HTTP server (podinfo) on port 9898 |
| `starfleet` | Pod `shuttle` | A client pod with `curl`, scheduled on a different node than `probe` |

Encryption is off at the start. WireGuard needs kernel support (Linux 5.6 or newer, or the WireGuard module) on the machine that runs the container engine.

## Practice tasks

- Confirm that the two pods run on different nodes with `kubectl -n starfleet get pods -o wide`.
- Note the encryption state before any change with `kubectl -n kube-system exec ds/cilium -c cilium-agent -- cilium-dbg encrypt status`.
- Enable WireGuard with a Helm upgrade that sets `encryption.enabled=true` and `encryption.type=wireguard`, restart the agents and read the encryption state on every agent.
- Print the `network.cilium.io/wg-pub-key` annotation of each `CiliumNode` and compare it with the public key that each agent reports.
- Send a request from `shuttle` to `probe` and explain why the application behaves the same as before.
