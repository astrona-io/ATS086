---
exam_objectives:
- Implementing Node and Pod Level Encryption
---
# Overview: Node Encryption And IPsec (Playground)

This is a playground, not a lab. It starts a fresh two-node kind cluster (Kubernetes v1.37) with Cilium 1.21.0-pre.4, enables WireGuard pod encryption, creates the example workloads and waits. There is no task, no `astrona submit` and no pass or fail.

Connect to it first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-playground-020-02)"
```

## What is in the cluster

| Namespace | Object | What it is |
| --- | --- | --- |
| `starfleet` | Deployment `probe` and Service `probe` | A small HTTP server (podinfo) on port 9898 |
| `starfleet` | Pod `shuttle` | A client pod with `curl`, scheduled on a different node than `probe` |

WireGuard pod encryption is on. Node-to-node encryption is off.

## Practice tasks

- Print `encrypt-node` from the ConfigMap `cilium-config`. The key is missing while node encryption is off.
- Find the control-plane node with `kubectl get nodes -l node-role.kubernetes.io/control-plane`. Cilium opts this node out of node encryption.
- Enable node-to-node encryption with a Helm upgrade that sets `encryption.nodeEncryption=true`, restart the agents and compare the `Encryption:` line of `cilium-dbg status` on the two nodes.
- Print the ConfigMap key `node-encryption-opt-out-labels`.
- Write the key line for an IPsec Secret and explain each field. Do not apply it, because this cluster uses WireGuard.
