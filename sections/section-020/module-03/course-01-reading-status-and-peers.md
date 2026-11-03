---
draft: true
exam_objectives:
- Implementing Node and Pod Level Encryption
---
# Reading Status And Peers

A working application does not show that its traffic is encrypted. The Cilium agent reports the encryption state of its node, and the node has a WireGuard interface that lists its peers. This part reads both, so that you can confirm the state before you test any packets.

## Enabling encryption

The playground starts without encryption. Enable WireGuard with the Helm chart, keep the existing values and restart the agents so that they read the new configuration.

<!-- astrona:playground:renew -->

```sh
helm repo add cilium https://helm.cilium.io
helm upgrade cilium cilium/cilium --version 1.20.2 --namespace kube-system --reuse-values --set encryption.enabled=true --set encryption.type=wireguard --wait --timeout 300s
kubectl -n kube-system rollout restart daemonset/cilium
kubectl -n kube-system rollout status daemonset/cilium --timeout=300s
```

The Helm chart writes `enable-wireguard: "true"` to the ConfigMap `cilium-config`. The agents read the ConfigMap only at start, so the restart is needed.

## The agent status

Each agent has a status command. The encryption line of its output names the mode and the tunnel interface.

```sh
kubectl -n kube-system exec ds/cilium -c cilium-agent -- cilium-dbg status | grep Encryption
```

The line starts with `Encryption: Wireguard`. It names the interface `cilium_wg0`, the public key of the node, the listening port 51871 and the number of peers. In a two-node cluster, each node has one peer. If the line says `Disabled`, the agent did not read the new setting.

The command `ds/cilium` selects one pod of the DaemonSet. To read both nodes, list the agent pods and query each one by name.

## The WireGuard interface

The agent creates a network interface named `cilium_wg0` on the node. The `wg` tool is not part of the agent image, but Cilium prints the same information in its own command.

```sh
kubectl -n kube-system exec ds/cilium -c cilium-agent -- cilium-dbg encrypt status
```

The output lists the encryption mode, the interface and each peer with its allowed addresses. A peer that is missing here has no tunnel, and traffic to that node is not encrypted.

## What you know now

The status line proves that the agent runs WireGuard, and the encrypt status lists the peers. A missing peer or a `Disabled` line means that the setting has not taken effect on that node. The next question is whether packets on the wire are really encrypted.

## Common pitfalls

> [!WARNING]
> - **Changing the Helm values without a restart.** The agents keep the old setting.
> - **Checking one node.** A second node can still have the old configuration.
> - **Ignoring the peer count.** One peer fewer than the number of other nodes means a missing tunnel.
