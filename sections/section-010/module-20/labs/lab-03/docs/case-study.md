---
exam_objectives:
- Securing Traffic with Network Policies
---
# Starting Environment

The namespace `starfleet-086-010-02-03` runs the Deployments `probe` and `ledger`, each with one podinfo pod and a Service of the same name on port 9898, and the client pod `shuttle`. The namespace `outpost-086-010-02-03` runs the client pods `auditor` (labels `app: auditor` and `role: auditor`) and `drifter` (label `app: drifter`). Each other pod has the label `app: <name>`, and the client pods contain `curl` and `nslookup`. CoreDNS runs in `kube-system` with the label `k8s-app: kube-dns`. Cilium 1.21.0-pre.4 is the network plugin. No NetworkPolicy exists.
