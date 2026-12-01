---
draft: true
exam_objectives:
- Implementing Node and Pod Level Encryption
---
# Key Management And Session Keys

Encryption is only as strong as the handling of its keys. With WireGuard, an administrator does not create or distribute keys by hand, but the exam and real incidents still ask where the keys live and who can read them. This part follows the keys from creation to use, and shows which of them you can see in the cluster.

## Two kinds of key

A WireGuard interface has a long-term key pair. The private key stays secret on the node. The public key is shared with every peer so the peers can recognise the node. The public key is also called the identity of the peer.

During a connection, two peers use their key pairs to agree on short-lived session keys. The session keys encrypt the packets. WireGuard replaces the session keys about every two minutes while traffic flows, so an attacker who captures one session key can decrypt only a short stretch of traffic.

## Where the keys live in Cilium

Each Cilium agent creates the key pair for the WireGuard interface `cilium_wg0` of its node. The private key stays on the node and is never written to the Kubernetes API. The agent publishes the public key on the `CiliumNode` object of the node, in the annotation `network.cilium.io/wg-pub-key`. The other agents watch the `CiliumNode` objects and add each public key as a peer on their own interface.

<!-- astrona:playground:renew -->

Enable WireGuard in the playground if it is not on yet, then print the public key of each node.

```sh
kubectl get ciliumnodes -o custom-columns='NODE:.metadata.name,KEY:.metadata.annotations.network\.cilium\.io/wg-pub-key'
```

The command prints one line per node with a base64 string. A node with an empty key column has no WireGuard interface yet, so check the agent status on that node.

## What an administrator can and cannot change

No Kubernetes object holds the private key, so there is no key Secret to protect with RBAC. The protection is the access to the node itself: a user who can open a shell on a node, or run `kubectl exec` into the agent pod, can read the private key file of that node. Limit who may exec into the `kube-system` namespace and who may log in to nodes.

The public keys are not secret. Anyone who can read `CiliumNode` objects can see them, which does no harm because a public key cannot decrypt traffic.

## Checking that the peers match

Every node must know every other node. On each agent, the peer list must hold one entry per other node, and each entry must carry the public key from the matching `CiliumNode`.

```sh
kubectl -n kube-system exec ds/cilium -c cilium-agent -- cilium-dbg status | grep -i encryption
```

The line shows the interface name, the public key of this node, the UDP port of the tunnel and the number of peers. In a two-node cluster the peer count is `1`. A count that is lower than the number of other nodes means that this agent has not yet seen a public key, so check the annotation on the missing node.

## When keys change

If an agent starts on a node that has no stored key, it creates a new key pair and publishes the new public key. The other agents replace the old peer entry when the annotation changes. Traffic can fail for a short time while the update spreads, and then recovers without any action. If it does not recover, compare the annotation with the key that `cilium-dbg status` shows on that node.

## What you know now

Each node holds a private key that never leaves it. The public key goes into a `CiliumNode` annotation, and every other agent reads it to build the peer list. Session keys change about every two minutes. The security of the keys depends on node access and on access to the agent pods, not on a Kubernetes Secret.

## Common pitfalls

> [!WARNING]
> - **Looking for a Secret that holds the WireGuard key.** In WireGuard mode no such Secret exists, so look at `CiliumNode`.
> - **Treating the public key annotation as a secret or as a setting.** It is output of the agent, so editing it breaks the peer entry.
> - **Giving broad `exec` rights in `kube-system`.** The right to run commands in an agent pod reaches the private key of that node.
