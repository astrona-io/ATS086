# Choosing An Encryption Approach

A network engineer must be able to justify a choice, not only run a command. Cilium offers WireGuard and IPsec, and a cluster can also encrypt in a service mesh or in the application. This page lists the questions that decide between them.

## Four places to encrypt

Encryption can happen at four layers:

- **The network plugin** encrypts between nodes. The application needs no change.
- **A service mesh** encrypts between workloads. Istio, for example, uses mutual TLS (mTLS), in which both ends of a connection show a certificate. This also proves which workload is at each end.
- **The application** uses TLS itself.
- **The cloud network** can encrypt between its own machines.

The layers do not exclude each other. The lower the layer, the less each application has to do, and the less the encryption says about which workload sent a request.

## WireGuard or IPsec

Both encrypt packets between nodes without changes to the application. The differences below decide most cases.

| Question | WireGuard | IPsec |
| --- | --- | --- |
| Key management | Automatic: each node creates its own key pair | A pre-shared key in a Secret, rotated by an administrator |
| Kernel | Linux 5.6 or newer, or the module installed | Standard kernel IPsec support |
| Algorithm | A fixed, modern set | Chosen in the key line, for example AES-GCM |
| Node traffic | Can be added with `encryption.nodeEncryption` | Not covered by that option |
| Operations | Few settings | A key Secret and a rotation procedure |

A cluster with no special compliance rule usually chooses WireGuard, because there is no key to create or rotate. A cluster that must show a named, approved algorithm, for example under FIPS (Federal Information Processing Standards), usually chooses IPsec.

Check what the playground uses at the moment:

```sh
kubectl -n kube-system exec ds/cilium -c cilium-agent -- cilium-dbg encrypt status
```

The first line names the mode, or says `Disabled` when no encryption is on.

## What each approach proves

Encryption in the plugin proves that traffic between two nodes cannot be read on the network. It does not prove which workload sent a request. A request from a compromised pod is encrypted like any other.

Mesh mTLS proves the identity of both workloads, and policy can use that identity. A mesh also protects traffic between pods on the same node, because the proxy encrypts before the packet leaves the pod. The price is a proxy per pod or per node and more parts to run. Cilium 1.20 also lists `ztunnel`, the node proxy of the Istio ambient mesh, as a value of `encryption.type`.

## Questions to ask in a design review

- Which links need protection: pod to pod across nodes, node to node, or traffic that leaves the cluster?
- Does a rule name an algorithm?
- Can the team run a key rotation on a schedule?
- Do all nodes have a kernel with the needed support?
- What is the processor budget? Encryption costs processor time and makes the largest usable packet smaller.

## Answering an exam scenario

- "Without changing applications" and "automatic keys" point to WireGuard.
- "Approved algorithm", "FIPS" or "pre-shared key" point to IPsec.
- "Also encrypt traffic between nodes" points to WireGuard with node encryption.
- "Prove the identity of the caller" means encryption between nodes is not enough. The answer includes mTLS and policy.

## Common pitfalls

> [!WARNING]
> - **Choosing by speed only.** The compliance rule or the key operations often decide before performance does.
> - **Claiming that node encryption proves identity.** It hides traffic on the wire. It does not say who sent it.
> - **Enabling two layers without a reason.** Encryption in the plugin and in a mesh together double the work for every packet.
