---
exam_objectives:
- Implementing Node and Pod Level Encryption
---
# Starting Environment

The cluster has two nodes, a control-plane node and a worker. Cilium 1.21.0-pre.4 is the network plugin. It runs as the DaemonSet `cilium` in `kube-system`, installed as the Helm release `cilium`, in the default VXLAN tunnel mode and with no encryption. The namespace `starfleet-086-020-01-01` runs the Deployment `probe` (podinfo, HTTP on port 9898) with the Service `probe`, and the pod `shuttle`, a client with `curl`. A pod anti-affinity rule keeps `shuttle` on another node than `probe`, so every request crosses the node network.
