# Overview: Verifying And Hardening Encryption (Playground)

This is a playground, not a lab. It starts a fresh two-node kind cluster (Kubernetes v1.35.0) with Cilium 1.20.2 as the network plugin, creates the example workloads, and waits. There is no task, no `astrona submit` and no pass or fail.

Connect to it first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-playground-020-03)"
```

## What is in the cluster

| Namespace | Object | What it is |
| --- | --- | --- |
| `starfleet` | Deployment `probe` and Service `probe` | A small HTTP server (podinfo) on port 9898 |
| `starfleet` | Pod `shuttle` | A client pod with `curl`, scheduled on a different node than `probe` |

Encryption is off at the start. WireGuard needs a kernel module on the machine that runs the container engine.

## Practice tasks

- Enable WireGuard with a Helm upgrade and restart the agents.
- Read the encryption line of `cilium-dbg status` and the output of `cilium-dbg encrypt status` on each agent.
- Install `tcpdump` in an agent container and capture on `cilium_wg0` and on `eth0` while `shuttle` sends requests.
- Enable strict mode for the pod range `10.244.0.0/16` and repeat the request.
- Print the `network.cilium.io/wg-pub-key` annotation of each `CiliumNode`.
