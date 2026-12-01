# Summary

By default, traffic between pods on different nodes crosses the node network in plain form. Transparent encryption lets the network plugin protect it without any change in the application. In Cilium, WireGuard is the simplest way to do this.

WireGuard is a VPN protocol in the Linux kernel with fixed cryptography. When it is on, each Cilium agent creates the interface `cilium_wg0` and a key pair. The private key stays in a file on the node. The public key goes into the annotation `network.cilium.io/wg-pub-key` on the `CiliumNode` of that node. Each agent reads the keys of the other nodes and adds one peer per remote node, with the pod addresses of that node as allowed IPs. Encrypted traffic travels as UDP on port 51871. The handshake replaces the session keys about every two minutes.

The datapath sends packets for pods on other nodes through `cilium_wg0`. Traffic that stays on one node is not encrypted. In VXLAN tunnel mode, traffic from a node or a host-network pod to a pod on another node travels in the tunnel and is encrypted too. Traffic to a node address is not covered by pod encryption.

Two Helm values turn WireGuard on: `encryption.enabled=true` and `encryption.type=wireguard`. The chart sets `enable-wireguard` in the ConfigMap `cilium-config`, and the agents read it only at start, so restart the DaemonSet `cilium`. To prove the result, check every agent with `cilium-dbg encrypt status`, compare the public keys with the `CiliumNode` annotations, and watch the byte counters of `cilium_wg0` grow while pods talk across nodes.

Encryption protects traffic on the wire, and network policy decides which pods may talk. A cluster needs both. A service mesh with mutual TLS is a second way to encrypt pod traffic.

Key facts to remember:

- Interface `cilium_wg0`, UDP port 51871, one peer per other node.
- The public key is on the `CiliumNode`. No Secret holds a WireGuard key.
- Same-node traffic is not encrypted.
- A changed setting needs an agent restart, and you check every agent, not one.

<!-- astrona:playground:destroy -->
