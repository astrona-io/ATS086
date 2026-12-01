---
draft: true
exam_objectives:
- Implementing Pod-level Authentication and Authorization
---
# Grant Least-Privilege Pod Access

Solve this question on: `terminal`

The namespace `starfleet` runs two client pods. The pod `shuttle` runs as the ServiceAccount `shuttle`, and the pod `scout` runs as the ServiceAccount `scout`. The namespace `outpost` is empty. Today neither ServiceAccount may list pods. The `shuttle` pod needs to read the pod list of its own namespace and nothing else.

Connect to the cluster first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-lab-040-03-01)"
```

1. Create a Role named `pod-reader` in `starfleet` that allows the verbs `get` and `list` on the resource `pods`.
2. Create a RoleBinding named `shuttle-pod-reader` in `starfleet` that gives the Role to the ServiceAccount `shuttle` only.
3. When you finish, the ServiceAccount `shuttle` must be able to list pods in `starfleet`, but not in `outpost`, and not list secrets. The ServiceAccount `scout` must not be able to list pods. A request from the `shuttle` pod to the API server with its mounted token must return HTTP 200.

Do not change the pods or the ServiceAccounts.
