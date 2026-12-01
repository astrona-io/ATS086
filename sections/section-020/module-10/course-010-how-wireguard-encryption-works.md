# How WireGuard Encryption Works In Cilium

Two nodes must agree on keys before they can encrypt traffic. In a cluster, nodes come and go, so this agreement has to happen without a person. This page shows how Cilium does it: how keys are created, how they travel through the Kubernetes API, which packets the datapath encrypts and which ones stay plain.

## What WireGuard is

WireGuard is a VPN protocol in the Linux kernel since version 5.6. A WireGuard interface is a virtual network interface. When the kernel routes a packet into it, WireGuard encrypts the packet, puts it in a UDP datagram and sends it to the remote endpoint. The remote kernel decrypts the datagram and delivers the inner packet.

Each WireGuard endpoint has a key pair. The interface configuration lists its peers. A peer entry holds three things:

- the public key of the remote endpoint;
- the remote address and UDP port;
- a list of allowed IP addresses.

The allowed IP list has two jobs. For outgoing packets it works as a routing table: a packet for one of those addresses goes to this peer. For incoming packets it works as a filter: WireGuard accepts a decrypted packet only when its source address is in the allowed list of the peer that sent it.

WireGuard does not negotiate algorithms. It always uses Curve25519 for the key exchange and ChaCha20-Poly1305 to encrypt and authenticate packets. So there are no cipher settings to get wrong.

## What the Cilium agent does

When WireGuard is on, each Cilium agent does four things on its node:

1. It creates the WireGuard interface `cilium_wg0`.
2. It creates a key pair. The private key stays on the node.
3. It publishes the public key in the annotation `network.cilium.io/wg-pub-key` on the `CiliumNode` object of its node.
4. It listens for WireGuard traffic on UDP port 51871.

Every agent also watches the `CiliumNode` objects of the other nodes. For each remote node, it adds a peer to `cilium_wg0`. The peer gets the public key from the annotation, the node address with port 51871 as endpoint, and the pod addresses of that node as allowed IPs. When a node joins or leaves, the agents add or remove the peer. That is the whole key distribution: the Kubernetes API carries the public keys, and the agents configure the kernel.

![Each agent publishes its public key on its CiliumNode and adds one peer for every other node](images/wireguard-key-exchange.svg)

## Which packets are encrypted

Cilium attaches eBPF programs to the network devices of the pods. eBPF programs are small programs that run inside the kernel. When a packet leaves a pod, the program looks up the destination address. If the destination is a pod on a remote node, Cilium sends the packet through `cilium_wg0`. The kernel encrypts it with the key of the peer whose allowed IPs contain that address. Then it sends the result from the node address to UDP port 51871 on the other node.

A packet to a pod on the same node does not go through the tunnel. It never leaves the node, and anyone who can read it there can already read the pod memory. Traffic to a Service address is first translated to the address of a backend pod, so the same rule applies to that backend.

## What the encryption covers

By default, WireGuard in Cilium encrypts traffic between Cilium-managed pods on different nodes. It does not encrypt these flows:

- traffic between pods on the same node;
- traffic to a node address, for example between two nodes, or between two pods that use the host network (`hostNetwork: true`), because they share the address of the node.

In the default tunnel routing mode, Cilium wraps pod traffic between nodes in VXLAN. VXLAN puts the original packet inside a UDP datagram on port 8472. With WireGuard on, the datapath of Cilium 1.21.0-pre.4 sends every VXLAN packet through `cilium_wg0`, and it leaves the node as WireGuard UDP on port 51871. Traffic from a node or a host-network pod to a pod on another node travels in the tunnel, so it is encrypted too. In native routing mode, there is no VXLAN wrapper, and pod traffic between nodes is only encrypted. Module 20 shows the coverage in detail.

## Enable it

Two Helm values turn WireGuard on: `encryption.enabled` and `encryption.type`. Their chart defaults are `false` and `ipsec`, so you must set both. Save the change to a file:

```yaml
encryption:
  enabled: true
  type: wireguard
```

Call the file `values-wireguard.yaml`. Then upgrade the release. The option `--reuse-values` keeps every value that is already set:

```sh
helm repo add cilium https://helm.cilium.io
helm upgrade cilium cilium/cilium --version 1.21.0-pre.4 --namespace kube-system --reuse-values -f values-wireguard.yaml
```

The chart writes `enable-wireguard: "true"` to the ConfigMap `cilium-config` in the namespace `kube-system`. The agents read this ConfigMap only when they start. Restart them and wait:

```sh
kubectl -n kube-system rollout restart daemonset/cilium
kubectl -n kube-system rollout status daemonset/cilium --timeout=300s
kubectl -n kube-system get configmap cilium-config -o jsonpath='{.data.enable-wireguard}{"\n"}'
```

The last command prints `true`. Check the result on the agent:

```sh
kubectl -n kube-system exec ds/cilium -c cilium-agent -- cilium-dbg encrypt status
```

The output names `Wireguard` as the encryption, `cilium_wg0` as the interface, the public key of this node and the number of peers. The number of peers is the number of nodes minus one, so in a two-node cluster you expect one peer.

## Why there is no central key service

Many encryption systems need a certificate authority or a key server. Cilium WireGuard needs neither. WireGuard identifies a peer only by its public key: there is no certificate to sign, no expiry date and no revocation list.

Trust comes from the Kubernetes API. The other agents trust a key because they read it from the API server. So anyone who may edit `CiliumNode` objects can replace a key and redirect traffic. Limit write access to these objects as tightly as access to nodes.

## Before you enable it on a real cluster

- Check that every node kernel supports WireGuard (`uname -r` shows 5.6 or newer, or the module is installed).
- Open UDP port 51871 between all nodes, in the host firewall and in any cloud security group.
- Plan for the processor cost. Every packet between nodes is encrypted and decrypted.
- Tools that read pod traffic on the node network now see only encrypted UDP datagrams.

## Common pitfalls

> [!WARNING]
> - **Setting only `encryption.type=wireguard`.** Without `encryption.enabled=true`, nothing changes.
> - **Expecting the agents to pick up the new ConfigMap value on their own.** Restart the DaemonSet `cilium`.
> - **Treating the peer count as the number of pods.** It counts the other nodes.
> - **Assuming pod encryption covers the nodes.** Traffic to a node address does not use the tunnel and stays plain.
