---
draft: true
exam_objectives:
- Implementing Node and Pod Level Encryption
---
# Choosing An Encryption Approach

A network engineer must justify a choice, not only run a command. Cilium offers WireGuard and IPsec, and a cluster can also encrypt in a service mesh or in the application. This part lists the questions that decide between them, so you can defend the choice in a design review or answer an exam scenario.

## Four places to encrypt

Encryption can happen at four layers. The network plugin can encrypt between nodes, which is transparent to the application. A service mesh sidecar or node proxy can encrypt between workloads with mutual TLS (mTLS), which also proves the identity of each workload. The application can use TLS itself. The cloud network can offer encryption between its own machines.

The layers do not exclude each other. The lower the layer, the less each application has to do, and the less the encryption can say about who a workload is.

## WireGuard or IPsec

Both options encrypt packets between nodes and work without changes to the application. The differences below decide most cases.

| Question | WireGuard | IPsec |
| --- | --- | --- |
| Key management | Automatic, each node makes its own key pair | A pre-shared key in a Secret, rotated by an administrator |
| Kernel | Linux 5.6 or later, or the module installed | Standard kernel IPsec support |
| Algorithm | A fixed, modern set | Configurable, including AES-GCM |
| Compliance | Not the usual choice for rules that name approved algorithms | Often chosen when a rule names the algorithm |
| Operations | Few settings | More settings and a key rotation procedure |

A cluster with no special compliance need usually chooses WireGuard, because there is no key to rotate. A cluster that must show an approved algorithm usually chooses IPsec.

## What each approach proves

Plugin-level encryption proves that traffic between two nodes of the cluster is not readable on the network. It does not prove which workload sent a request. A request from a compromised pod is encrypted like any other.

Mesh mTLS proves the identity of the two workloads, and policy can use that identity. A mesh protects traffic between pods on the same node as well, because the proxy encrypts before the packet enters the node network. The price is a proxy per pod or per node and more moving parts.

<!-- astrona:playground:renew -->

Check what the playground uses at the moment.

```sh
kubectl -n kube-system exec ds/cilium -c cilium-agent -- cilium-dbg status | grep -i encryption
```

The line says `Disabled` when no encryption is on, and names the mode when it is.

## Questions to ask in a design review

Ask which links need protection: pod to pod across nodes, node to node, or traffic that leaves the cluster. Ask who must be able to read each link, and for how long. Ask whether a rule names an algorithm. Ask whether the team can run a key rotation. Ask whether the nodes have a kernel with the needed support. Ask what the performance budget is, because encryption costs CPU and reduces the usable packet size.

## Answering an exam scenario

When a scenario says "without changing applications" and "automatic keys", the answer is WireGuard. When it says "approved algorithm" or "FIPS", the answer is IPsec. When it says "prove the identity of the caller", encryption between nodes is not enough, and the answer includes mTLS with policy.

## What you know now

The four layers solve different problems. WireGuard and IPsec both encrypt between nodes without application changes. WireGuard has automatic keys and few settings, and IPsec allows a chosen algorithm and needs a rotation procedure. Only mTLS proves workload identity.

## Common pitfalls

> [!WARNING]
> - **Choosing by speed only.** The compliance rule or the key operations often decide the choice before performance does.
> - **Claiming that node encryption proves identity.** It does not, so say what it protects.
> - **Enabling two layers without a reason.** Encryption in the plugin and in a mesh together double the overhead.
