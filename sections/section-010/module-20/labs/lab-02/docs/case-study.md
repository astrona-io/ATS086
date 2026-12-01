---
exam_objectives:
- Securing Traffic with Network Policies
---
# Starting Environment

The namespace `starfleet-086-010-02-02` runs the Deployment `probe`, one podinfo pod with the label `app: probe`, and the Service `probe` on port 9898. The namespace `outpost-086-010-02-02` runs the client pods `auditor` (labels `app: auditor` and `role: auditor`) and `drifter` (label `app: drifter`). The namespace `relay-086-010-02-02` runs the client pod `wayfarer` (labels `app: wayfarer` and `role: auditor`). Both client namespaces carry the label `zone: frontier`. The client pods contain `curl`. Cilium 1.21.0-pre.4 is the network plugin. No NetworkPolicy exists.
