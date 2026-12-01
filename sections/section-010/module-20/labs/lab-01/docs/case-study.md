---
exam_objectives:
- Securing Traffic with Network Policies
---
# Starting Environment

The namespace `starfleet-086-010-02-01` runs the Deployments `probe` and `ledger`, each with one podinfo pod and a Service of the same name on port 9898, and the client pod `shuttle`, which contains `curl` and `nslookup`. Each pod has the label `app: <name>`. CoreDNS runs in `kube-system` with the label `k8s-app: kube-dns`, and the namespace carries the label `kubernetes.io/metadata.name: kube-system` that Kubernetes sets on every namespace. Cilium 1.21.0-pre.4 is the network plugin. No NetworkPolicy exists.
