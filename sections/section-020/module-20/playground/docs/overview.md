---
exam_objectives:
- Implementing Node and Pod Level Encryption
---
# Overview: Strict Ingress And IPsec (Playground)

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

WireGuard pod encryption is on. Strict ingress mode is off.

## Practice tasks

- Print `enable-encryption-strict-mode-ingress` from the ConfigMap `cilium-config`. The key is missing while strict ingress mode is off.
- Enable strict ingress mode with a Helm upgrade that sets `encryption.strictMode.ingress.enabled=true`, restart the agents and check `EnableEncryptionStrictModeIngress` in `cilium-dbg config -r -o json` on both nodes.
- Check that `shuttle` still gets HTTP 200 from `probe` on the other node.
- Write the key line for an IPsec Secret and explain each field. Do not apply it, because this cluster uses WireGuard.
