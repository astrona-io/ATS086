---
exam_objectives:
- Implementing Node and Pod Level Encryption
---
# Overview: Verifying And Hardening Encryption (Playground)

This is a playground, not a lab. It starts a fresh two-node kind cluster (Kubernetes v1.37) with Cilium 1.21.0-pre.4 as the network plugin, creates the example workloads, and waits. There is no task, no `astrona submit` and no pass or fail.

Connect to it first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-playground-020-03)"
```

## What is in the cluster

| Namespace | Object | What it is |
| --- | --- | --- |
| `starfleet` | Deployment `probe` and Service `probe` | A small HTTP server (podinfo) on port 9898 |
| `starfleet` | Pod `shuttle` | A client pod with `curl`, scheduled on a different node than `probe` |

Encryption is off at the start. WireGuard needs kernel support (Linux 5.6 or newer, or the WireGuard module) on the machine that runs the container engine.

## Practice tasks

- Enable WireGuard with a Helm upgrade and restart the agents.
- Read `cilium-dbg encrypt status` and the `Encryption:` line of `cilium-dbg status` on each agent.
- Install `tcpdump` in the agent container on the `probe` node. Capture on `eth0` with the filter `udp port 51871`, and on `cilium_wg0` with the filter `tcp port 9898`, while `shuttle` sends requests.
- Enable strict egress mode with `encryption.strictMode.egress.enabled=true`, `cidr=10.244.0.0/16` and `allowRemoteNodeIdentities=true`, restart the agents and repeat the request.
- Check what each agent loaded with `cilium-dbg config -r -o json`.
