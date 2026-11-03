---
draft: true
exam_objectives:
- Implementing Pod-level Authentication and Authorization
---
# Workload Identity Capstone

Solve this question on: `terminal`

Istio runs in sidecar mode. The namespace `starfleet` is injected and runs the Service `probe` (pod label `app=probe`) and the client pods `shuttle` and `scout`. The pod `drifter` in the namespace `outpost` has no sidecar. Today every pod can call `probe` with any method. Lock the Service down so that only `shuttle` can read from it.

Connect to the cluster first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-lab-040-cap)"
```

1. Require strict mutual TLS for the whole namespace `starfleet`.
2. Create an AuthorizationPolicy in `starfleet` for the pods with the label `app=probe`. It must allow only the identity of the service account `shuttle` in `starfleet`, and only the HTTP method `GET`.
3. When you finish, a `GET` request from `shuttle` to `http://probe.starfleet:9898/healthz` must return 200 and a `POST` request from `shuttle` must return 403. A request from `scout` must return 403. A request from `drifter` must not succeed.

Do not change the workloads.
