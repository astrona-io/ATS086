---
draft: true
exam_objectives:
- Implementing Node and Pod Level Encryption
---
# Enable WireGuard Strict Mode

Solve this question on: `terminal`

Cilium 1.20.2 runs in the namespace `kube-system` as the Helm release `cilium`. The pod `shuttle` and the Service `probe` in the namespace `starfleet` run on different nodes, and their traffic crosses the node network in plain form. Enable WireGuard encryption and turn on strict mode for the pod range, so that unencrypted pod traffic between nodes is dropped.

Connect to the cluster first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-lab-020-03-01)"
```

1. Upgrade the Helm release `cilium` to enable encryption of type `wireguard`. Keep the values that are already set.
2. Enable strict mode for the CIDR `10.244.0.0/16`, and allow remote node identities because node-to-node encryption stays off.
3. Make sure that every Cilium agent runs with the new configuration.
4. When you finish, every agent must report `Wireguard` in its encryption status line, the Helm values must show strict mode enabled for `10.244.0.0/16`, and `shuttle` must still receive HTTP 200 from `http://probe.starfleet:9898/healthz`.

Do not change the workloads.
