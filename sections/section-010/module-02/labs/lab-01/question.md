---
draft: true
exam_objectives:
- Securing Traffic with Network Policies
---
# Restrict Egress To A Port And DNS

Solve this question on: `terminal`

The pod `shuttle` in `starfleet` currently reaches every pod. It must talk to the `probe` pods on TCP port 9898 and to nothing else, although it must still resolve names through the cluster DNS service. The `ledger` pods in the same namespace serve the same port and must become unreachable from `shuttle`.

Connect to the cluster first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-lab-010-02-01)"
```

1. Create a NetworkPolicy named `shuttle-egress` in `starfleet`. It must select the pods with the label `app: shuttle` and isolate egress.
2. Allow egress to the pods with the label `app: probe` on TCP port 9898.
3. Allow egress to the cluster DNS pods (label `k8s-app: kube-dns` in the namespace `kube-system`) on UDP and TCP port 53.
4. When you finish, a request from `shuttle` to `http://probe.starfleet:9898/healthz` must return HTTP 200, and a request to `http://ledger.starfleet:9898/healthz` must fail.

Use the standard Kubernetes `NetworkPolicy` kind. Do not delete the policy afterwards.
