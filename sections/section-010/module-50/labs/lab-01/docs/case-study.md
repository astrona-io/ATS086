---
exam_objectives:
- Securing Traffic with Network Policies
---
# Starting Environment

The namespace `starfleet-086-010-05-01` runs the Deployments `probe` and `ledger`, each with one podinfo pod, and the client pod `shuttle`, which contains `curl` and `nslookup`. The podinfo containers name their ports `http` (TCP 9898), `http-metrics` (TCP 9797) and `grpc` (TCP 9999). The Services `probe` and `ledger` publish port 9898 only, so the other ports are reached by pod IP. Each pod has the label `app: <name>`. CoreDNS runs in `kube-system` with the label `k8s-app: kube-dns`. Cilium 1.21.0-pre.4 is the network plugin, and it supports `endPort`. The pod network is `10.244.0.0/16`, inside `10.0.0.0/8`. No NetworkPolicy exists.
