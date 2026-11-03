---
draft: true
exam_objectives:
- Securing Traffic with Network Policies
---
# Isolate A Namespace With Default Deny

Solve this question on: `terminal`

The namespace `starfleet` holds the `probe` Service (port 9898), the `probe` pods and the client pod `shuttle`. The pod `drifter` runs in the namespace `outpost`. Today every pod can reach every other pod. The `probe` pods must accept connections only from the `shuttle` pod, on TCP port 9898.

Connect to the cluster first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-lab-010-01-01)"
```

1. Create a NetworkPolicy named `default-deny-ingress` in `starfleet`. It must select every pod in the namespace, isolate ingress and have no ingress rules.
2. Create a NetworkPolicy named `allow-shuttle-to-probe` in `starfleet`. It must select the pods with the label `app: probe` and allow ingress only from pods with the label `app: shuttle`, on TCP port 9898.
3. When you finish, a request from `shuttle` to `http://probe.starfleet:9898/healthz` must return HTTP 200, and the same request from `drifter` must fail.

Use the standard Kubernetes `NetworkPolicy` kind. Do not delete the policies afterwards.
