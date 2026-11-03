---
draft: true
exam_objectives:
- Implementing Node and Pod Level Encryption
---
# Enable Node-To-Node Encryption

Solve this question on: `terminal`

Cilium 1.20.2 runs in the namespace `kube-system` as the Helm release `cilium` with WireGuard pod encryption. Traffic between the nodes and between pods and nodes is still in plain form. Enable node-to-node encryption and keep the pod encryption and the application working.

Connect to the cluster first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-lab-020-02-01)"
```

1. Upgrade the Helm release `cilium` to add node-to-node encryption. Keep the values that are already set.
2. Make sure that every Cilium agent runs with the new configuration.
3. When you finish, the ConfigMap `cilium-config` must have `encrypt-node` and `enable-wireguard` set to `true`, every agent must report `Wireguard` in its encryption status line, and `shuttle` must still receive HTTP 200 from `http://probe.starfleet:9898/healthz`.

Do not change the workloads.
