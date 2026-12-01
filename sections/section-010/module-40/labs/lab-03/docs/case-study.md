---
exam_objectives:
- Securing Traffic with Network Policies
---
# Starting Environment

The namespace `starfleet-086-010-04-03` runs the Deployment `probe` with one podinfo pod and the Service `probe` on TCP port 9898, plus the client pod `shuttle`. The namespace `outpost-086-010-04-03` runs the client pod `drifter`. Each pod has the label `app: <name>`, and the client pods contain `curl`. Cilium 1.21.0-pre.4 is the network plugin, installed with Helm as the release `cilium` in `kube-system`. Its settings live in the ConfigMap `cilium-config`. The CiliumNetworkPolicy `probe-from-shuttle` in `starfleet-086-010-04-03` admits `shuttle` to the `probe` pods on TCP 9898.
