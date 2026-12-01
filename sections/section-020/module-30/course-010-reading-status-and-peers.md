# Reading Status And Peers

A working application does not show that its traffic is encrypted. The Cilium agent reports the encryption state of its node, and it can print the configuration it loaded when it started. This page reads both, so that you know the state before you look at any packet.

## Enable WireGuard in the playground

The playground starts without encryption. Save the values in `values-wireguard.yaml`:

```yaml
encryption:
  enabled: true
  type: wireguard
```

Upgrade the release, keep the existing values and restart the agents:

```sh
helm repo add cilium https://helm.cilium.io
helm upgrade cilium cilium/cilium --version 1.21.0-pre.4 --namespace kube-system --reuse-values -f values-wireguard.yaml --wait --timeout 300s
kubectl -n kube-system rollout restart daemonset/cilium
kubectl -n kube-system rollout status daemonset/cilium --timeout=300s
```

## Three places that show the configuration

The same setting shows up in three places, and each one answers a different question:

| Place | Command | Question it answers |
| --- | --- | --- |
| Helm release | `helm -n kube-system get values cilium` | What did the administrator ask for? |
| ConfigMap | `kubectl -n kube-system get configmap cilium-config -o yaml` | What will an agent read when it starts? |
| Running agent | `cilium-dbg config -r -o json` in the agent | What did this agent load when it started? |

When the three disagree, the last one is the truth for traffic. An agent that started before a change still runs the old setting.

`cilium-dbg config -r` prints the full runtime configuration of the agent. With `-o json` the output is JSON, and the field names match the agent options, for example `EncryptNode` or `EnableEncryptionStrictModeEgress`. Filter it on your machine:

```sh
kubectl -n kube-system exec ds/cilium -c cilium-agent -- cilium-dbg config -r -o json | grep -i encrypt
```

## The agent status

`cilium-dbg encrypt status` prints the encryption state of one agent:

```sh
kubectl -n kube-system exec ds/cilium -c cilium-agent -- cilium-dbg encrypt status
```

With WireGuard, the output shows `Encryption: Wireguard`, the interface `cilium_wg0`, the public key of the node and the number of peers. In a two-node cluster, each node has one peer. If it shows `Disabled`, the agent runs with the old setting.

`cilium-dbg status` gives the same facts on one line. Its `Encryption:` line also names the listen port, 51871:

```sh
kubectl -n kube-system exec ds/cilium -c cilium-agent -- cilium-dbg status | grep Encryption
```

`ds/cilium` picks one pod of the DaemonSet. To read every node, loop over the agent pods:

```sh
for pod in $(kubectl -n kube-system get pods -l k8s-app=cilium -o name); do
  kubectl -n kube-system exec "$pod" -c cilium-agent -- cilium-dbg encrypt status
done
```

## The peers

The debug output lists each peer of `cilium_wg0` with its public key, endpoint, allowed IPs and last handshake. `jq` runs on your machine and picks the `encryption` section:

```sh
kubectl -n kube-system exec ds/cilium -c cilium-agent -- cilium-dbg debuginfo --output json | jq .encryption
```

A peer that is missing here has no tunnel, and traffic to that node is not encrypted. A peer without a recent handshake has a tunnel that never came up.

## Common pitfalls

> [!WARNING]
> - **Changing the Helm values without a restart.** The ConfigMap changes, but the running agents keep the old setting.
> - **Checking one node.** A second node can still run the old configuration.
> - **Ignoring the peer count.** Fewer peers than other nodes means a missing tunnel.
