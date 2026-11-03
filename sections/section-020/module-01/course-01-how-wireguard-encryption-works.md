---
draft: true
exam_objectives:
- Implementing Node and Pod Level Encryption
---
# How WireGuard Encryption Works In Cilium

Two nodes that exchange pod traffic must agree on keys before they can encrypt. In a cluster with many nodes, this agreement has to be automatic, because nodes appear and disappear. This part explains how Cilium solves it: how keys are created, how they are shared through the Kubernetes API, how the datapath chooses which packets to encrypt and what is left unencrypted.

## What WireGuard is

WireGuard is a VPN protocol that is part of the Linux kernel since version 5.6. A WireGuard interface is a virtual network interface. A packet that the kernel routes into the interface is encrypted, wrapped in a UDP datagram and sent to the remote endpoint. The remote kernel decrypts it and delivers the inner packet.

Each WireGuard endpoint has a key pair. The configuration of an interface lists its peers. A peer entry has the public key of the remote endpoint, the remote address and port, and a list of allowed IP addresses. The allowed IP list works as a routing table: packets for those addresses go to this peer. For incoming packets, it works as a filter: a decrypted packet is accepted only when its source address is in the allowed list of the peer that sent it.

WireGuard does not negotiate algorithms. It uses fixed modern ones: Curve25519 for key exchange, ChaCha20-Poly1305 for encryption and authentication. It keeps session keys fresh by a handshake that repeats on a timer. That gives a small, fixed design with few settings.

## What the Cilium agent does

When WireGuard is enabled, each Cilium agent creates a WireGuard interface named `cilium_wg0` on its node and generates a key pair. The private key stays on the node. The agent publishes the public key in the annotation `network.cilium.io/wg-pub-key` on the `CiliumNode` object of the node. The agent listens for UDP traffic on port 51871.

Every agent also watches the `CiliumNode` objects of the other nodes. For each remote node it adds a peer to `cilium_wg0`. The peer has the public key from the annotation, the node address with port 51871 as endpoint, and the pod IP addresses of that node as allowed IPs. When a node is added or removed, the agents add or remove the peer. This is the whole key distribution: the Kubernetes API carries the public keys and the agents configure the kernel.

Print the annotation of a node. The command lists the annotations of the `CiliumNode` objects:

```sh
kubectl get ciliumnodes -o jsonpath='{range .items[*]}{.metadata.name}{"\n"}{.metadata.annotations}{"\n"}{end}'
```

Once WireGuard is enabled, each node shows an annotation with the key `network.cilium.io/wg-pub-key`. Without WireGuard, the key is absent.

## How a packet is chosen for encryption

Cilium attaches eBPF programs to the network devices of the pods. When a packet leaves a pod for an address that belongs to a pod on a remote node, the datapath looks up the destination in its maps. For these packets, Cilium sends the packet through `cilium_wg0`. The kernel encrypts it with the key of the peer whose allowed IPs contain the destination, and sends it from the node address as UDP to port 51871.

A packet to a pod on the same node does not go through the tunnel. The documentation states this directly: packets are not encrypted when they are destined to the same node from which they were sent, because the raw traffic can be observed on that node anyway. Traffic from a pod to a Service address is first translated to a backend pod address, so the same rule applies to the backend address.

## What the encryption covers

By default, WireGuard encryption covers traffic between Cilium-managed pods on different nodes. It does not cover traffic from a pod to a node, from a node to a pod or between two nodes. It also does not cover traffic from pods that use the host network, because they are not Cilium-managed endpoints with their own addresses. Node-level traffic has its own option.

When Cilium runs in tunnel routing mode (VXLAN or Geneve), pod traffic is encapsulated twice: first by the tunnel and then by WireGuard. In native routing mode the packets are only encrypted.

## Enable it and read the status

Enable WireGuard with two Helm values. If you installed Cilium with Helm, an upgrade keeps your other values when you add `--reuse-values`. Add the chart repository and upgrade:

```sh
helm repo add cilium https://helm.cilium.io
helm upgrade cilium cilium/cilium --version 1.20.2 --namespace kube-system --reuse-values --set encryption.enabled=true --set encryption.type=wireguard
```

The chart writes `enable-wireguard: "true"` to the ConfigMap `cilium-config` in the namespace `kube-system`. The agents read the ConfigMap at start, so they must restart. Check the rollout of the DaemonSet and the ConfigMap key:

```sh
kubectl -n kube-system rollout status daemonset/cilium --timeout=300s
kubectl -n kube-system get configmap cilium-config -o jsonpath='{.data.enable-wireguard}{"\n"}'
```

If the agents did not restart after the upgrade, run `kubectl -n kube-system rollout restart daemonset/cilium` and wait again. Then read the status of one agent:

```sh
kubectl -n kube-system exec ds/cilium -- cilium-dbg status | grep Encryption
```

The line starts with `Encryption: Wireguard`. The documentation shows the line in the form `Encryption: Wireguard [cilium_wg0 (Pubkey: <..>, Port: 51871, Peers: 2)]`. The number of peers equals the number of nodes minus one, so in a two-node cluster you expect one peer.

## What you know now

WireGuard encryption needs no certificate authority and no key distribution service of its own. Each agent creates a key pair, publishes the public key on its `CiliumNode`, and configures one peer per other node on the interface `cilium_wg0`. The datapath routes packets for remote pods through that interface, and the kernel encrypts them into UDP datagrams on port 51871. Traffic inside one node stays plain.

You can read the status and the ConfigMap key, but you have not yet looked at the traffic. The tunnel and the failure cases still need to be inspected.

## Why the design needs no central service

Many encryption systems need a central component: a certificate authority, a key server or a controller that hands out secrets. Cilium WireGuard has none of these. The reason is that WireGuard identifies a peer by its public key alone. There is no certificate to sign, no expiry date to track in a separate system and no revocation list.

Trust comes from the Kubernetes API. A node can publish a public key on its own `CiliumNode` object only when it has the credentials of its agent. The other agents trust the key because it comes from the API server. This means that anyone who can edit `CiliumNode` objects can replace a key and redirect traffic. Limit write access to these objects the same way you limit access to nodes.

The cost of this design is that the key pair is tied to the node. When a node is rebuilt, the agent creates a new key pair and publishes the new public key. The other agents see the change on the `CiliumNode` object and update the peer. Traffic to that node pauses until the update arrives.

## Questions to ask before you enable it

Check these points on a real cluster before the change:

- Does every node kernel include WireGuard? Run `uname -r` on the node and check that the version is 5.6 or newer, or that the module is installed.
- Is UDP port 51871 open between all nodes, in the host firewall and in any cloud security group?
- Do you rely on a tool that reads pod traffic on the node, such as a network monitor? After the change it sees encrypted datagrams between nodes.
- Is the CPU budget of the nodes large enough? Encryption costs processor time for each packet, and the cost grows with traffic.

## Common pitfalls

- Expecting a changed ConfigMap value to take effect without an agent restart.
- Forgetting that the control plane, kubelet and node traffic are not covered by the pod encryption option.
- Treating the peer count as the number of pods. It counts nodes.
- Using a firewall that allows TCP only between nodes. WireGuard needs UDP 51871.
