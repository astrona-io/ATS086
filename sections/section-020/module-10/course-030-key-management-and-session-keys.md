# Key Management And Session Keys

Encryption is only as strong as the handling of its keys. With WireGuard in Cilium, nobody creates or copies keys by hand. You still need to know where the keys live and who can read them, because that decides who can read the traffic.

## Two kinds of key

A WireGuard interface has a long-term key pair:

- The **private key** stays secret on the node.
- The **public key** goes to every peer, so the peers can encrypt for this node and recognise it.

When two peers start to talk, they use their key pairs in a handshake to agree on short-lived **session keys**. The session keys encrypt the packets. WireGuard repeats the handshake about every two minutes while traffic flows and replaces the session keys each time. So someone who steals one session key can decrypt only a short stretch of traffic.

## Where the keys live in Cilium

Each Cilium agent creates the key pair for `cilium_wg0` on its own node. The agent stores the private key in a file on the node, `/var/run/cilium/cilium_wg0.key`. The private key is never written to the Kubernetes API. The agent publishes only the public key, in the annotation `network.cilium.io/wg-pub-key` on the `CiliumNode` of its node. The other agents read that annotation and add the key as a peer.

Print the public key of each node:

```sh
kubectl get ciliumnodes -o custom-columns='NODE:.metadata.name,KEY:.metadata.annotations.network\.cilium\.io/wg-pub-key'
```

The command prints one line per node with a base64 string. Compare each key with the `Public key:` line of `cilium-dbg encrypt status` on the agent of that node. They must be equal.

## Who can read the keys

No Kubernetes Secret holds a WireGuard private key, so there is no Secret to protect with RBAC (role-based access control). The protection is the access to the node:

- A user who can open a shell on a node can read the key file of that node.
- A user who can run `kubectl exec` in the Cilium agent pod can read it too, because the agent sees the same file.

Limit who may use `exec` in the namespace `kube-system` and who may log in to nodes.

The public keys are not secret. Anyone who can read `CiliumNode` objects can see them, which does no harm, because a public key cannot decrypt traffic. Write access to `CiliumNode` objects matters more: a changed key redirects the traffic of that node.

## When keys change

When an agent starts and finds a stored private key, it reuses it. When it finds none, for example on a rebuilt node, it creates a new key pair and publishes the new public key. The other agents see the changed annotation and replace the peer. Traffic to that node can fail for a short time while the change spreads, and then it recovers without any action.

If it does not recover, compare the annotation with the key that the agent reports, and check that the peer count on every other agent is still right.

## Compared with IPsec

Cilium can also encrypt with IPsec. IPsec works differently: an administrator creates the key, stores it in a Kubernetes Secret and rotates it by hand. With WireGuard, the agents create and exchange keys on their own, and the handshake rotates the session keys.

## Common pitfalls

> [!WARNING]
> - **Looking for a Secret that holds the WireGuard key.** In WireGuard mode no such Secret exists. The public keys are on the `CiliumNode` objects, and the private key is a file on each node.
> - **Treating the public key annotation as a setting.** The agent writes it. Editing it breaks the peer on the other nodes.
> - **Giving broad `exec` rights in `kube-system`.** The right to run commands in an agent pod reaches the private key of that node.
