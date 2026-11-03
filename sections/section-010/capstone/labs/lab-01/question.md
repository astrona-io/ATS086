---
draft: true
exam_objectives:
- Securing Traffic with Network Policies
---
# Network Policy Capstone

Solve this question on: `terminal`

The namespace `starfleet` runs the `probe` and `ledger` Services (both on TCP 9898) and the client `shuttle`. The namespace `outpost` runs the pods `drifter` and `auditor`; only `auditor` carries the label `role: auditor`. Everything is open today. Close the namespace and open only the paths that the application needs.

Connect to the cluster first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-lab-010-cap)"
```

1. Create a NetworkPolicy named `default-deny-all` in `starfleet` that isolates ingress and egress of every pod and has no rules.
2. Allow the `probe` pods to receive TCP 9898 from the `shuttle` pod and from pods labeled `role: auditor` in the namespace `outpost` (both selectors in one list item). Name the policy `probe-ingress`.
3. Allow the `shuttle` pod to send traffic to the `probe` pods on TCP 9898 and to the cluster DNS pods on port 53 (UDP and TCP). Name the policy `shuttle-egress`.
4. When you finish, `shuttle` and `auditor` must receive HTTP 200 from `http://probe.starfleet:9898/healthz`. `drifter` must fail, and `shuttle` must fail towards `http://ledger.starfleet:9898/healthz`.

Use the standard Kubernetes `NetworkPolicy` kind. Do not delete the policies afterwards.
