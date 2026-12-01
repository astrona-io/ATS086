# Verifying And Hardening Encryption

Turning encryption on is one step. Proving that traffic is encrypted, and that nothing can bypass the encryption, is a second step. This module shows how to verify WireGuard encryption in Cilium, how to look at the packets with `tcpdump`, how to drop unencrypted pod traffic with strict mode and how to read the signs of a broken tunnel.

## What you will learn

- How to read the encryption state of every agent and the configuration it loaded at start.
- How to prove encryption with `tcpdump` on the node: WireGuard on UDP port 51871, plain TCP between node addresses and IPsec as ESP.
- How to find a flow that still crosses the node network in plain form.
- How to enable strict egress mode, so that unencrypted pod traffic to the pod range is dropped.
- How keys, packet size and a blocked port show up when something breaks.

## Terms used in this module

- **Peer** is another node that the local node has a WireGuard tunnel to.
- **Handshake** is the exchange that starts a WireGuard session between two peers.
- **`tcpdump`** is a Linux tool that captures packets on a network interface and prints them.
- **VXLAN** (Virtual Extensible LAN) is the tunnel that Cilium uses by default between nodes. It wraps a packet in UDP on port 8472. It does not encrypt.
- **Strict mode** is a Cilium option that drops pod traffic that should be encrypted but is not.
- **MTU** (maximum transmission unit) is the largest packet an interface sends without splitting it.

## Your playground

The playground is a two-node kind cluster with Cilium 1.21.0-pre.4 and no encryption at the start:

| Namespace | Object | What it is |
| --- | --- | --- |
| `starfleet` | Deployment `probe` and Service `probe` | A small HTTP server on port 9898 |
| `starfleet` | Pod `shuttle` | A client pod with `curl`, on a different node than `probe` |

Launch the playground and keep it running while you read:

<!-- astrona:playground -->

Check that the nodes and the agents are ready:

```sh
kubectl get nodes
kubectl -n kube-system get pods -l k8s-app=cilium -o wide
```

## Common pitfalls

> [!WARNING]
> - **Reading the status of one agent only.** Each agent reports only its own node.
> - **Taking a working application as proof of encryption.** Plain traffic works as well.
> - **Enabling strict mode before every node has its tunnel.** Traffic to a node without a tunnel is dropped.
