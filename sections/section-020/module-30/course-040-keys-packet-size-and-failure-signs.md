# Keys, Packet Size And Failure Signs

Three details decide whether an encrypted cluster stays healthy: the keys that the nodes exchange, the packet size that the extra WireGuard header leaves, and the signs of a broken tunnel. This page looks at each one with a command you can run.

## Public keys

Each agent creates its own WireGuard key pair. The private key stays on the node. The public key is in the annotation `network.cilium.io/wg-pub-key` on the `CiliumNode` of the node, and the other agents read it to configure their peers.

```sh
kubectl get ciliumnodes -o custom-columns='NAME:.metadata.name,KEY:.metadata.annotations.network\.cilium\.io/wg-pub-key'
```

Each node shows a key. It must equal the `Public key:` that `cilium-dbg encrypt status` prints on the agent of that node. A mismatch means that the peers hold an old key.

## Packet size

WireGuard adds its own header to every packet. The agent lowers the MTU of the pod interfaces by this overhead, so that an encrypted packet still fits in the MTU of the node:

```sh
kubectl -n starfleet exec shuttle -- cat /sys/class/net/eth0/mtu
```

The value is lower than the MTU of the node. If a device on the path drops large packets, small requests work and large responses hang. This pattern points to the packet size, not to a policy.

## Failure signs

A broken tunnel looks like a network fault between pods on different nodes: requests time out, but pods on the same node still reach each other. Check these items in order:

1. The number of peers in `cilium-dbg encrypt status` on every agent.
2. The public key in the `CiliumNode` annotation against the key that the agent reports.
3. UDP port 51871 between the nodes. A firewall that blocks it stops every tunnel. A capture on `eth0` then shows packets that leave one node and never arrive at the other.
4. The agent log, for errors about the WireGuard device.

```sh
kubectl -n kube-system logs ds/cilium -c cilium-agent --tail=200 | grep -i wireguard
```

The filter prints only the lines that mention WireGuard. An empty result means that the agent logged nothing about it in the last 200 lines.

With strict mode on, a broken tunnel shows the same symptom, but the packets are dropped on the sending node. They never appear on `eth0`, not even as plain VXLAN.

## Common pitfalls

> [!WARNING]
> - **Blaming policy for a timeout between nodes.** Check the peers and the UDP port first.
> - **Ignoring the packet size.** Small requests succeed and large responses hang.
> - **Copying keys by hand.** The agents manage the WireGuard keys.
