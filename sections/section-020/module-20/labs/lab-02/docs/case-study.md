---
exam_objectives:
- Implementing Node and Pod Level Encryption
---
# Starting Environment

The cluster has two nodes, a control-plane node and a worker. Cilium 1.21.0-pre.4 runs in `kube-system` as the Helm release `cilium`, in VXLAN tunnel mode, with no encryption. The Secret `cilium-ipsec-keys` does not exist. The namespace `starfleet-086-020-02-02` runs the Deployment `probe` (podinfo, HTTP on port 9898) with the Service `probe`, and the client pod `shuttle` on the other node. The host kernel needs IPsec support for the agents to install their states.
