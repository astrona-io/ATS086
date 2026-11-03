---
draft: true
exam_objectives:
- Securing Traffic with Network Policies
---
# Find And Fix A Broken NetworkPolicy

Solve this question on: `terminal`

The namespace `starfleet` holds the `probe` Service (port 9898) and the client pod `shuttle`. The pod `drifter` runs in the namespace `outpost`. An administrator applied two NetworkPolicy objects, but `shuttle` cannot reach the `probe` Service. The `probe` pods must accept connections only from `shuttle`, on TCP port 9898.

Connect to the cluster first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-lab-010-04-01)"
```

1. Find out why the request from `shuttle` to `http://probe.starfleet:9898/healthz` fails. There is more than one fault.
2. Fix the policy `allow-shuttle-to-probe` in `starfleet`. Keep its name. Do not delete `default-deny-ingress`.
3. When you finish, the request from `shuttle` must return HTTP 200, and the same request from `drifter` must not return HTTP 200.

Use the standard Kubernetes `NetworkPolicy` kind.
