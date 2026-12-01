# Transparent Encryption With WireGuard

Pod traffic in a Kubernetes cluster is not encrypted by default. When a pod on one node sends a packet to a pod on another node, the packet crosses the node network in plain form. Anyone who can capture traffic on that network can read it. Application-level TLS (Transport Layer Security) protects the content only for the applications that use it.

Transparent encryption moves this protection into the network plugin. The plugin encrypts packets when they leave one node and decrypts them on the other node. The application needs no change and sees the same connection as before. This module shows how Cilium does this with WireGuard, a virtual private network (VPN) protocol that is built into the Linux kernel.

## What you will learn

- Why pod traffic between nodes is plain text without encryption, and which traffic WireGuard covers.
- How every Cilium agent creates a key pair, publishes its public key and builds one peer per other node.
- How to enable WireGuard with two Helm values and restart the agents.
- How to prove that it works with `cilium-dbg encrypt status`, the `CiliumNode` annotations and the counters of the interface `cilium_wg0`.
- Where the keys live and who can read them.
- How encryption and network policy work together.

## Terms used in this module

- **Transparent encryption** is encryption that the network plugin applies, so the application needs no change.
- **WireGuard** is a VPN protocol in the Linux kernel. It uses public-key cryptography, sends its packets over UDP and uses one virtual interface per node.
- **Peer** is a remote WireGuard endpoint. In Cilium, each node has one peer for every other node.
- **Key pair** is a private key and a public key. The private key stays on the node. Other nodes use the public key to encrypt packets for that node.
- **`CiliumNode`** is the custom resource in which Cilium stores data for each node, including the WireGuard public key.
- **`cilium-dbg`** is the debug tool inside the Cilium agent container. Older guides call it `cilium`, so `cilium encrypt status` in older material is the same command as `cilium-dbg encrypt status`.

## Your playground

Your playground is a two-node kind cluster with Cilium 1.21.0-pre.4 as the network plugin. WireGuard is off at the start. The cluster has these workloads:

| Namespace | Object | What it is |
| --- | --- | --- |
| `starfleet` | Deployment `probe` and Service `probe` | A small HTTP server on port 9898 |
| `starfleet` | Pod `shuttle` | A client pod with `curl`, on a different node than `probe` |

The two workloads run on different nodes on purpose. Only traffic that crosses from one node to another is encrypted. Launch the playground and keep it running while you read:

<!-- astrona:playground -->

Check the starting state. List where each pod runs, then send one request:

```sh
kubectl -n starfleet get pods -o wide
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

The `NODE` column shows two different node names, and the request prints `200`. Now ask an agent for its encryption state:

```sh
kubectl -n kube-system exec ds/cilium -c cilium-agent -- cilium-dbg encrypt status
```

The first line reads `Encryption: Disabled`. After you enable WireGuard, the same command reports `Wireguard`.

## Kernel requirement

WireGuard runs in the Linux kernel. Linux 5.6 and newer include it (`CONFIG_WIREGUARD`). A kind node is a container, so it uses the kernel of the machine that runs the container engine. If that kernel has no WireGuard support, the agent cannot create the interface `cilium_wg0` and logs an error at start.

## Common pitfalls

> [!WARNING]
> - **Testing with two pods on the same node.** Traffic that stays on one node is not encrypted, so the test proves nothing.
> - **Reading a working application as proof.** The application works the same with and without encryption. Only the node shows the proof.
> - **Blocking UDP port 51871 between nodes.** The tunnel never completes, and traffic between nodes fails.
