---
draft: true
exam_objectives:
- Implementing Node and Pod Level Encryption
---
# Summary

By default the traffic between pods on different nodes travels in plain form over the node network. Transparent encryption lets the network plugin protect it without any change in the application. In Cilium, WireGuard provides this protection.

## What you learned

WireGuard is a kernel VPN protocol with fixed cryptography. Each Cilium agent creates the interface `cilium_wg0`, generates a key pair, keeps the private key on the node and publishes the public key in the annotation `network.cilium.io/wg-pub-key` on its `CiliumNode`. The agents read the keys of the other nodes through the Kubernetes API and configure one peer for each remote node, with the pod addresses of that node as allowed IPs. Encrypted traffic travels as UDP on port 51871.

The datapath sends packets for pods on other nodes through the tunnel interface. Traffic that stays on one node is not encrypted. The default scope is traffic between Cilium-managed pods. Traffic that involves the node itself is not covered by this option.

Two Helm values enable the feature: `encryption.enabled=true` and `encryption.type=wireguard`. They set `enable-wireguard` in the ConfigMap `cilium-config`, and the agents must restart to read it. The status line `Encryption: Wireguard` on every agent, the annotation on every node and the peer list with recent handshakes confirm that it works. The kernel must support WireGuard, and UDP port 51871 must be open between the nodes.

- The application sees no difference, so only the node shows the proof.
- The peer count equals the number of nodes minus one.
- Same-node traffic is not encrypted.
- Check every agent and every node, not only one.

WireGuard keys belong to each node. The Cilium agent creates the key pair, publishes the public key on the node and rotates session keys on its own. Encryption protects traffic on the wire and network policy decides which pods may talk, so a cluster needs both.

<!-- astrona:playground:destroy -->
