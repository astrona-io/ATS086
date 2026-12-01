---
draft: true
exam_objectives:
- Implementing Node and Pod Level Encryption
---
# Enable WireGuard Pod Traffic Encryption

Solve this question on: `terminal`

Cilium 1.20.2 runs in the namespace `kube-system` as the Helm release `cilium`. The pod `shuttle` and the Service `probe` in the namespace `starfleet` run on different nodes, and their traffic crosses the node network in plain form. Enable transparent encryption with WireGuard for pod traffic and keep the application working.

Connect to the cluster first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-lab-020-01-01)"
```

1. Upgrade the Helm release `cilium` to enable encryption of type `wireguard`. Keep the values that are already set.
2. Make sure that every Cilium agent runs with the new configuration.
3. When you finish, the ConfigMap `cilium-config` must have `enable-wireguard` set to `true`, every agent must report `Wireguard` in its encryption status line, and `shuttle` must still receive HTTP 200 from `http://probe.starfleet:9898/healthz`.

Do not change the workloads.
