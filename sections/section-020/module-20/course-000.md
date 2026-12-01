# Node Encryption And IPsec

Pod encryption protects traffic between pods. It does not protect traffic that starts or ends at a node. The kubelet that probes a pod on another node, a pod on the host network and two nodes that talk to each other still send plain packets. This module closes that gap with node-to-node encryption. It also covers the second encryption method in Cilium: IPsec (Internet Protocol Security).

## What you will learn

- Which traffic pod encryption leaves plain, and how node-to-node encryption covers it.
- Why control-plane nodes opt out of node encryption, and how to see which node opted out.
- How to create the IPsec key Secret in the right format and enable IPsec.
- How to rotate the IPsec key with the next key ID, without restarting the agents.
- How to choose between WireGuard, IPsec and a service mesh.
- Where encryption applies on the path of a request to a Service.

## Terms used in this module

- **Node-to-node encryption** extends WireGuard to traffic between nodes, from pods to nodes and from nodes to pods.
- **Opt-out label** is a node label that tells Cilium not to encrypt node traffic to and from that node.
- **IPsec** is a set of protocols that encrypts IP packets in the kernel. Cilium uses ESP (Encapsulating Security Payload), which is IP protocol 50 and neither TCP nor UDP.
- **Pre-shared key (PSK)** is a secret that both ends hold before they talk.
- **Key ID** is the number at the start of the IPsec key line. It is also the SPI (Security Parameter Index) of the ESP packets, so it tells every node which key encrypted a packet.

## Your playground

Your playground is a two-node kind cluster with Cilium 1.21.0-pre.4. WireGuard pod encryption is on. Node encryption is off. The workloads are:

| Namespace | Object | What it is |
| --- | --- | --- |
| `starfleet` | Deployment `probe` and Service `probe` | A small HTTP server on port 9898 |
| `starfleet` | Pod `shuttle` | A client pod with `curl`, on a different node than `probe` |

Launch the playground and keep it running while you read:

<!-- astrona:playground -->

Check the starting state:

```sh
kubectl -n kube-system get configmap cilium-config -o jsonpath='{.data.enable-wireguard}{"\n"}'
kubectl -n kube-system get configmap cilium-config -o jsonpath='{.data.encrypt-node}{"\n"}'
```

The first command prints `true`. The second prints an empty line: the chart writes the key `encrypt-node` only when node encryption is on.

## Common pitfalls

> [!WARNING]
> - **Assuming pod encryption covers everything.** Node traffic and host-network pods stay plain until you enable node encryption.
> - **Reading an empty `encrypt-node` as an error.** An absent key means that node encryption is off.
