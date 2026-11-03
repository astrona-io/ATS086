---
draft: true
exam_objectives:
- Implementing Node and Pod Level Encryption
---
# Verifying And Hardening Encryption

Turning encryption on is one step. Proving that traffic is encrypted, and that nothing can bypass the encryption, is a second step that an administrator must do. This module teaches how to verify WireGuard encryption in Cilium, how to look at the packets, how to block unencrypted pod traffic with strict mode, and how to read the signs of a broken tunnel.

## Learning objectives

After this module you can:

- Read the encryption line of the agent status and the list of peers.
- Show that pod traffic leaves a node as WireGuard packets on UDP port 51871.
- Enable strict mode so that unencrypted pod traffic between nodes is dropped.
- Check the public key that each node publishes.
- Explain how the extra header of WireGuard changes the maximum packet size.

## Before you start

You need to know what WireGuard encryption does in Cilium. The playground is the two-node kind cluster with Cilium 1.20.2 and no encryption at the start:

| Namespace | Object | What it is |
| --- | --- | --- |
| `starfleet` | Deployment `probe` and Service `probe` | A small HTTP server on port 9898 |
| `starfleet` | Pod `shuttle` | A client pod with `curl` |

Launch the playground:

<!-- astrona:playground -->

Check that the cluster runs and that the agents are ready.

```sh
kubectl get nodes
kubectl -n kube-system get pods -l k8s-app=cilium -o wide
```

## How the module is organised

The first part reads the status and the peers. The second part captures packets. The third part covers strict mode, and a graded lab follows it. The fourth part covers keys, packet size and failure signs. A summary closes the module.

## Words used in this module

- **Peer** is another node that the local node has a WireGuard tunnel to.
- **Handshake** is the exchange of keys between two peers that starts a tunnel session.
- **Strict mode** is a Cilium option that drops pod traffic between nodes when it is not encrypted.
- **MTU** (maximum transmission unit) is the largest packet size that an interface sends without splitting it.

## Common pitfalls

> [!WARNING]
> - Reading the status of one agent only. Each agent reports its own node.
> - Assuming that a working application proves encryption. Plain traffic works as well.
> - Enabling strict mode without checking that all nodes have the tunnel.
