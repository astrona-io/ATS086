---
draft: true
exam_objectives:
- Implementing Pod-level Authentication and Authorization
---
# Require Strict Mutual TLS

Solve this question on: `terminal`

Istio runs in sidecar mode. The namespace `starfleet` is injected and runs the Service `probe` and the client pods `shuttle` and `scout`. The pod `drifter` in the namespace `outpost` has no sidecar. Today, `probe` accepts plain connections from `drifter`. Make the namespace `starfleet` accept only mutual TLS.

Connect to the cluster first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-lab-040-01-01)"
```

1. Create a PeerAuthentication named `default` in the namespace `starfleet` that applies to the whole namespace and sets the mode to `STRICT`.
2. When you finish, `shuttle` must still receive HTTP 200 from `http://probe.starfleet:9898/healthz`, and `drifter` must not reach the Service.

Do not remove sidecars and do not change the workloads.
