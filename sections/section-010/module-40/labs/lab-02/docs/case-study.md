---
exam_objectives:
- Securing Traffic with Network Policies
---
# Starting Environment

The namespace `starfleet-086-010-04-02` runs the Deployment `probe` with one podinfo pod and the Service `probe` on TCP port 9898, plus the client pods `shuttle` and `tug`. The namespace `outpost-086-010-04-02` runs the client pod `drifter`. Each pod has the label `app: <name>`. Every client sends a request to `http://probe.starfleet-086-010-04-02:9898/healthz` every five seconds. Cilium 1.21.0-pre.4 is the network plugin, with Hubble, Hubble Relay and Hubble UI switched on. The `hubble` command runs inside each Cilium agent pod, and the Hubble UI tab shows the flows of the cluster. The CiliumNetworkPolicy `probe-ingress` protects the `probe` pods.
