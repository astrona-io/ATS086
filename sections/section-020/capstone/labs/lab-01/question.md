---
draft: true
exam_objectives:
- Implementing Node and Pod Level Encryption
---
# Encryption Capstone

Solve this question on: `terminal`

Cilium 1.20.2 runs in the namespace `kube-system` as the Helm release `cilium`, without encryption. The pod `shuttle` and the Service `probe` in the namespace `starfleet` run on different nodes. A security review requires that pod traffic and node traffic between nodes are encrypted with WireGuard.

Connect to the cluster first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-lab-020-cap)"
```

1. Upgrade the Helm release `cilium` to enable WireGuard encryption for pod traffic and node-to-node encryption. Keep the values that are already set.
2. Make sure that every Cilium agent runs with the new configuration.
3. When you finish, the ConfigMap `cilium-config` must have `enable-wireguard` and `encrypt-node` set to `true`, every agent must report `Wireguard` in its encryption status line, every `CiliumNode` must carry the annotation `network.cilium.io/wg-pub-key`, and `shuttle` must still receive HTTP 200 from `http://probe.starfleet:9898/healthz`.

Do not change the workloads.
