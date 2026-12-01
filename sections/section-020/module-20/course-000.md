# Strict Ingress And IPsec

Pod encryption protects traffic between pods. Traffic to a node address, for example between two nodes, still crosses the network in plain form, and a node still accepts plain pod traffic unless you tell it not to. This module shows which flows WireGuard covers in tunnel mode and how strict ingress mode drops plain pod traffic on the receiving node. It also covers the second encryption method in Cilium: IPsec (Internet Protocol Security).

## What you will learn

- Which traffic WireGuard encrypts in tunnel mode, and which traffic stays plain.
- Why this course does not use node encryption: it is deprecated upstream.
- How to enable strict ingress mode and check that every agent loaded it.
- How to create the IPsec key Secret in the right format and enable IPsec.
- How to rotate the IPsec key with the next key ID, without restarting the agents.
- How to choose between WireGuard, IPsec and a service mesh.
- Where encryption applies on the path of a request to a Service.

## Terms used in this module

- **Node address** is the IP address of a node. Host-network pods use it too.
- **Strict ingress mode** is a Cilium option that drops pod traffic arriving from another node when it did not come through the WireGuard tunnel.
- **IPsec** is a set of protocols that encrypts IP packets in the kernel. Cilium uses ESP (Encapsulating Security Payload), which is IP protocol 50 and neither TCP nor UDP.
- **Pre-shared key (PSK)** is a secret that both ends hold before they talk.
- **Key ID** is the number at the start of the IPsec key line. It is also the SPI (Security Parameter Index) of the ESP packets, so it tells every node which key encrypted a packet.

## Your playground

Your playground is a two-node kind cluster with Cilium 1.21.0-pre.4. WireGuard pod encryption is on. Strict ingress mode is off. The workloads are:

| Namespace | Object | What it is |
| --- | --- | --- |
| `starfleet` | Deployment `probe` and Service `probe` | A small HTTP server on port 9898 |
| `starfleet` | Pod `shuttle` | A client pod with `curl`, on a different node than `probe` |

Launch the playground and keep it running while you read:

<!-- astrona:playground -->

Check the starting state:

```sh
kubectl -n kube-system get configmap cilium-config -o jsonpath='{.data.enable-wireguard}{"\n"}'
kubectl -n kube-system get configmap cilium-config -o jsonpath='{.data.enable-encryption-strict-mode-ingress}{"\n"}'
```

The first command prints `true`. The second prints an empty line: the chart writes the key `enable-encryption-strict-mode-ingress` only when strict ingress mode is on.

## Common pitfalls

> [!WARNING]
> - **Assuming pod encryption covers everything.** Traffic between node addresses stays plain.
> - **Reading an empty `enable-encryption-strict-mode-ingress` as an error.** An absent key means that strict ingress mode is off.
