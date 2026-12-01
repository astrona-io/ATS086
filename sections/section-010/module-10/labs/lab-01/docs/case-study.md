---
exam_objectives:
- Securing Traffic with Network Policies
---
# Starting Environment

The namespace `starfleet-086-010-01-01` runs the Deployments `probe` and `ledger`, each with one podinfo pod and a Service of the same name, and the client pod `shuttle`. The Services listen on port 9898 and send requests to the container port named `http`, which is TCP port 9898. The namespace `outpost-086-010-01-01` runs the client pod `drifter`. Each pod has the label `app: <name>`, and the client pods contain `curl`. Cilium 1.21.0-pre.4 is the network plugin. No NetworkPolicy exists.
