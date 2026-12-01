---
exam_objectives:
- Securing Traffic with Network Policies
---
# Starting Environment

The namespace `starfleet-086-010-03-03` runs the Deployment `probe` with one podinfo pod and the Service `probe` on TCP port 9898, plus the client pod `shuttle`. The namespace `outpost-086-010-03-03` runs the client pod `drifter`. Each pod has the label `app: <name>`, and the client pods contain `curl` and `nslookup`. CoreDNS runs in `kube-system` with the label `k8s-app: kube-dns` and forwards names outside the cluster to the DNS server of the host. Cilium 1.21.0-pre.4 is the network plugin. The kubelet of each node listens on TCP port 10250. No policy exists, so `shuttle` can connect anywhere.
