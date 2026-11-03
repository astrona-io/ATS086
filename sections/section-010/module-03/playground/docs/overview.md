# Overview: Cilium Policies: Layer 7, Entities And DNS (Playground)

This is a playground, not a lab. It starts a fresh two-node kind cluster (Kubernetes v1.35.0) with Cilium 1.20.2 as the network plugin, creates the example workloads, and waits. There is no task, no `astrona submit` and no pass or fail.

Connect to it first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-playground-010-03)"
```

## What is in the cluster

| Namespace | Object | What it is |
| --- | --- | --- |
| `starfleet` | Deployment `probe` and Service `probe` | A small HTTP server (podinfo) on port 9898 |
| `starfleet` | Pod `shuttle` | A client pod with `curl`, in the same namespace as `probe` |
| `outpost` | Pod `drifter` | A client pod with `curl`, in another namespace |

No policy exists at the start.

## Practice tasks

- Request `http://probe.starfleet:9898/healthz` and `/version` from `shuttle`. Both succeed.
- Create a CiliumNetworkPolicy that selects `app: probe` and allows `app: shuttle` on TCP 9898. Check that `drifter` is blocked.
- Add an `http` rule that allows only `GET` on `/healthz`. Request `/version` and read the HTTP 403 response.
- Run `kubectl -n starfleet get cnp` and `kubectl -n starfleet describe cnp` to read the status.
- Create a CiliumClusterwideNetworkPolicy and compare it with a namespaced policy.

