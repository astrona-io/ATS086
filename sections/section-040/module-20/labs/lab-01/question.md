---
draft: true
exam_objectives:
- Implementing Pod-level Authentication and Authorization
---
# Allow One Workload Identity

Solve this question on: `terminal`

Istio runs in sidecar mode, and the namespace `starfleet` already requires strict mutual TLS. The Service `probe` runs there with the pod label `app=probe`. The client pods `shuttle` and `scout` use the service accounts `shuttle` and `scout`. Today both pods can call `probe`. Only `shuttle` may call it.

Connect to the cluster first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-lab-040-02-01)"
```

1. Create an AuthorizationPolicy in the namespace `starfleet` that applies to the pods with the label `app=probe`, has the action `ALLOW` and allows requests from the identity of the service account `shuttle` in the namespace `starfleet`.
2. When you finish, `shuttle` must receive HTTP 200 from `http://probe.starfleet:9898/healthz`, and `scout` must receive HTTP 403.

Do not remove the PeerAuthentication and do not change the workloads.
