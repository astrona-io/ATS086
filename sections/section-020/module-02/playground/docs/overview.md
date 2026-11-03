# Overview: Node Encryption And IPsec (Playground)

This is a playground, not a lab. It starts a fresh two-node kind cluster (Kubernetes v1.35.0) with Cilium 1.20.2, enables WireGuard pod encryption, creates the example workloads and waits. There is no task, no `astrona submit` and no pass or fail.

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

- Print `encrypt-node` from the ConfigMap `cilium-config` and note the value.
- Run `kubectl get nodes -L node-role.kubernetes.io/control-plane` and find the node that is opted out.
- Enable node-to-node encryption with a Helm upgrade and restart the agents.
- Read the encryption line on every agent and compare the lines of the two nodes.
- Print the ConfigMap option `node-encryption-opt-out-labels`.
- Write the IPsec Secret command into a file and explain each field. Do not apply it, because the cluster uses WireGuard.
