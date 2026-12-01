---
exam_objectives:
- Securing Traffic with Network Policies
---
# Starting Environment

The namespace `starfleet-086-010-04-04` runs the Deployment `probe` with one podinfo pod and the Service `probe` on TCP port 9898, plus the client pod `shuttle`. The namespace `outpost-086-010-04-04` runs the client pod `drifter`. Each pod has the label `app: <name>`. Both clients send a request to `http://probe.starfleet-086-010-04-04:9898/healthz` every five seconds. Cilium 1.21.0-pre.4 is the network plugin, with Hubble switched on. The `cilium-dbg` and `hubble` commands run inside each Cilium agent pod. No policy exists.
