---
exam_objectives:
- Implementing Node and Pod Level Encryption
---
# Starting Environment

The cluster has two nodes, a control-plane node and a worker. Cilium 1.21.0-pre.4 runs in `kube-system` as the Helm release `cilium`, in the default VXLAN tunnel mode, with `encryption.type=wireguard` and node-to-node encryption off. The namespace `starfleet-086-020-03-02` runs the Deployment `probe` (podinfo, HTTP on port 9898) with the Service `probe` on one node, and next to it the Deployment `beacon` (podinfo in the host network, HTTP on port 7070) with the Service `beacon`. The client pod `shuttle` and the pod `relay` run on the other node; `relay` uses the host network and sends a request with an `X-Flight-Code` header to `beacon` every 2 seconds. The Cilium agent image has no `tcpdump`; the agent can install it with `apt-get`, which needs internet access from the node.
