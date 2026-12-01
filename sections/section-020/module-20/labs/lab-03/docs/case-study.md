---
exam_objectives:
- Implementing Node and Pod Level Encryption
---
# Starting Environment

The cluster has two nodes, a control-plane node and a worker. Cilium 1.21.0-pre.4 runs in `kube-system` as the Helm release `cilium`, in VXLAN tunnel mode, with `encryption.enabled=true` and `encryption.type=ipsec`. The Secret `cilium-ipsec-keys` holds one line with key ID 3, the algorithm `rfc4106(gcm(aes))`, a random key and the size 128. The chart defaults keep the key watcher on, so the agents read a changed Secret without a restart. The namespace `starfleet-086-020-02-03` runs the Deployment `probe` (podinfo, HTTP on port 9898) with the Service `probe`, and the client pod `shuttle` on the other node.
