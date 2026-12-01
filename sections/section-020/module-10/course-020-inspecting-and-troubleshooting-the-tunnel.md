# Inspecting And Troubleshooting The Tunnel

The application cannot tell you whether its traffic is encrypted. Transparent encryption is invisible to it. You need to look at the cluster objects and at the nodes. This page shows where the evidence is, in the order you check it, and the failures you meet most often.

## The setting in the ConfigMap

The ConfigMap `cilium-config` holds the setting that the agents read at start:

```sh
kubectl -n kube-system get configmap cilium-config -o jsonpath='{.data.enable-wireguard}{"\n"}'
```

The value `true` means that the agents were told to use WireGuard. It does not mean that they did. An agent that started before the change still runs the old setting. The next checks show what the agents really do.

## The status of every agent

`cilium-dbg encrypt status` prints the encryption state of one agent. With WireGuard, it prints these fields:

- `Encryption:` with the value `Wireguard`;
- `Interface:` with the value `cilium_wg0`;
- `Public key:` with the public key of this node;
- `Number of peers:` with the number of other nodes this agent knows.

Check every agent, not only one. One node with an old agent breaks the traffic of every pod on that node:

```sh
for pod in $(kubectl -n kube-system get pods -l k8s-app=cilium -o name); do
  kubectl -n kube-system exec "$pod" -c cilium-agent -- cilium-dbg encrypt status
done
```

`cilium-dbg status` gives a one-line summary as well. Its `Encryption:` line names WireGuard, the interface, the public key, the port 51871 and the peer count:

```sh
kubectl -n kube-system exec ds/cilium -c cilium-agent -- cilium-dbg status | grep Encryption
```

An agent that still reports `Disabled` runs with the old configuration. Restart the DaemonSet `cilium`.

## The public keys in the API

Each `CiliumNode` carries the public key of its agent once the agent has created `cilium_wg0`:

```sh
kubectl get ciliumnodes -o custom-columns='NODE:.metadata.name,KEY:.metadata.annotations.network\.cilium\.io/wg-pub-key'
```

Every node must show a key, and each key must equal the `Public key:` that the agent on that node reports. A node without a key has an agent that failed to start WireGuard. Read its log to find out why:

```sh
kubectl -n kube-system logs <cilium pod name> -c cilium-agent
```

## The peer list

The debug output shows the WireGuard state of the interface, peer by peer. The command prints JSON, and `jq`, a JSON tool on your own machine, picks the `encryption` section:

```sh
kubectl -n kube-system exec ds/cilium -c cilium-agent -- cilium-dbg debuginfo --output json | jq .encryption
```

For each peer, the section lists its public key, its endpoint, its allowed IP addresses and the time of the last handshake. Two things must be true for traffic to flow:

- The public key of each peer equals the key that the remote node publishes.
- The allowed IPs of a peer contain the pod addresses of that remote node.

A missing or very old handshake time means that the two nodes never completed a handshake. The usual causes are a firewall that blocks UDP port 51871 and a wrong node address.

## Traffic through the interface

The strongest evidence is that real pod traffic passes `cilium_wg0`. Every network interface counts the bytes it receives. Read the counter on the node that runs `probe`, send requests from `shuttle`, and read it again. The agent runs in the host network of its node, so it sees the interfaces of that node:

```sh
NODE=$(kubectl -n starfleet get pods -l app=probe -o jsonpath='{.items[0].spec.nodeName}')
AGENT=$(kubectl -n kube-system get pods -l k8s-app=cilium --field-selector spec.nodeName="$NODE" -o name)
kubectl -n kube-system exec "$AGENT" -c cilium-agent -- ip -s link show cilium_wg0
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
kubectl -n kube-system exec "$AGENT" -c cilium-agent -- ip -s link show cilium_wg0
```

The request prints `200`, and the `RX` byte count of `cilium_wg0` grows. That proves the request reached the node through the WireGuard tunnel. A packet capture on the node network gives the same proof from the outside, and it is covered with the other verification tools.

## Common failures

- **The kernel has no WireGuard support.** The agent cannot create `cilium_wg0` and logs an error. The `CiliumNode` gets no key.
- **UDP port 51871 is blocked.** The keys and the status look correct, but the peer list shows no handshake, and requests between nodes time out.
- **Only some agents restarted.** For a short time some nodes encrypt and others do not. Traffic between them can fail until every agent runs the same setting.
- **Pods on the same node.** The counters of `cilium_wg0` do not move. This is correct: same-node traffic is not encrypted.
- **Packet size.** WireGuard adds its own header, so the largest packet a pod can send gets smaller. Cilium lowers the pod MTU (maximum transmission unit) to make room. A network that drops large packets shows this as connections that open and then hang.

## Disabling encryption

To switch off, set `encryption.enabled=false` in a Helm upgrade and restart the agents. The agents remove `cilium_wg0`, and pod traffic travels plain again. Traffic between nodes can fail for a short time while agents run different settings, so plan the change like any rollout.

## Common pitfalls

> [!WARNING]
> - **Checking only one agent.** Every node needs its own WireGuard agent, its own key and the right number of peers.
> - **Trusting the ConfigMap alone.** It shows what the agents should do, not what they do.
> - **Measuring with pods on the same node.** The tunnel carries only traffic between nodes.
> - **Editing the `wg-pub-key` annotation by hand.** The agent writes it. A wrong value breaks the peer on every other node.
