---
draft: true
exam_objectives:
- Implementing Node and Pod Level Encryption
---
# Keys, Packet Size And Failure Signs

Three details decide whether an encrypted cluster stays healthy: the keys that the nodes exchange, the packet size that the extra WireGuard header leaves, and the signs that a tunnel is broken. This part looks at each one with a command that you can run.

## Public keys

Each agent creates its own WireGuard key pair. The private key stays on the node. The public key is published as an annotation on the `CiliumNode` object of the node, and the other agents read it to configure their peers.

<!-- astrona:playground:renew -->

```sh
kubectl get ciliumnodes -o custom-columns='NAME:.metadata.name,KEY:.metadata.annotations.network\.cilium\.io/wg-pub-key'
```

Each node shows a key. The key in this list must match the key in the encryption status line of the same node. A mismatch means that the peers hold an old key.

## Packet size

WireGuard adds a header to each packet. The agent lowers the MTU of the pod interfaces by this overhead, which is 60 bytes for IPv4, so that an encrypted packet still fits in the node MTU.

```sh
kubectl -n starfleet exec shuttle -- cat /sys/class/net/eth0/mtu
```

The value is lower than the node MTU. If a path in the network drops large packets, small requests work and large responses hang. This pattern points to an MTU problem and not to a policy.

## Failure signs

A broken tunnel looks like a network fault between pods on different nodes: requests time out, but pods on the same node still work. Check these items in order.

1. The peer count in the encryption status line.
2. The public key in the `CiliumNode` annotation against the key in the status.
3. UDP port 51871 between the nodes. A firewall that blocks it stops all tunnels.
4. The agent log for errors about the WireGuard device.

```sh
kubectl -n kube-system logs ds/cilium -c cilium-agent --tail=50 | grep -i wireguard
```

The filter prints only the lines that mention WireGuard. An empty result means that the agent logged nothing about it in the last 50 lines.

## What you know now

Keys come from the nodes and travel through the Kubernetes API as annotations. The header costs packet size, and a path that drops large packets breaks only large responses. A fixed order of checks finds a broken tunnel faster than guessing.

## Common pitfalls

> [!WARNING]
> - **Blaming policy for a timeout between nodes.** Check the peers and the UDP port first.
> - **Ignoring MTU.** Small requests succeed and large responses hang.
> - **Copying keys by hand.** The agents manage the keys.
