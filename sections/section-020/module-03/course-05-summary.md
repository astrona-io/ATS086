---
draft: true
exam_objectives:
- Implementing Node and Pod Level Encryption
---
# Summary

Proof of encryption comes from three places: the agent status, the packets on the node interface, and a rule that drops anything unencrypted. The encryption line of the agent status names WireGuard, the interface `cilium_wg0`, the port 51871 and the number of peers. The list of peers must contain every other node.

A packet capture on `cilium_wg0` shows plain pod packets, because encryption happens after that point. A capture on the node interface shows UDP packets on port 51871 and no plain pod traffic. The absence of the application port on the node interface is the proof.

Strict mode turns that proof into a rule. It drops pod traffic between nodes that is not encrypted, within a CIDR that normally equals the pod range. It needs the correct range, peers on every node and, when node encryption is off, the option that allows remote node identities.

Each agent creates its own key pair and publishes the public key on its `CiliumNode`. The header of WireGuard reduces the usable packet size by 60 bytes for IPv4. A fixed order of checks finds a broken tunnel: peers, keys, UDP port 51871 and the agent log.

- Status line: mode, interface, port and peers.
- Node interface capture: UDP 51871 and no plain pod traffic.
- Strict mode: drops unencrypted pod traffic.
- Large responses that hang point to MTU.

<!-- astrona:playground:destroy -->
