---
draft: true
exam_objectives:
- Implementing Node and Pod Level Encryption
---
# Summary

Pod encryption leaves node traffic in plain form: traffic between nodes, from pods to nodes and from nodes to pods. Node-to-node encryption closes this gap, and IPsec offers a second method for pod traffic.

## What you learned

Node-to-node encryption is an addition to WireGuard, and it is enabled with `encryption.nodeEncryption=true`. The agents add the node addresses to the allowed IPs of each peer, so node traffic uses the same tunnel as pod traffic. The ConfigMap key is `encrypt-node`. Control-plane nodes are opted out by default through the label `node-role.kubernetes.io/control-plane`, because the tunnel setup needs the API server. The feature is beta and has limits with some load balancer modes.

IPsec reads a pre-shared key from the Secret `cilium-ipsec-keys` in the namespace of Cilium. The value has four fields: key ID, algorithm, hexadecimal key and size. A plus sign after the key ID turns on per-tunnel keys. The traffic is ESP, and a capture that filters for ESP shows it. Key rotation patches the Secret with the next key ID, in the range 1 to 15, and the agents roll out the new key. Do not rotate during an upgrade, and do not change the algorithm or the size during a rotation.

- Pod encryption alone does not protect node traffic.
- The control plane is opted out of node encryption by default.
- The IPsec Secret must be in the same namespace as Cilium.
- Rotation is a task that the operator runs.

The choice between WireGuard and IPsec depends on the kernel, the required algorithms and the need for key rotation control. Encryption applies to traffic between pods and nodes, and the path through a Service must be checked too, because the destination pod can be on another node.

<!-- astrona:playground:destroy -->
