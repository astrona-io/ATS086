# Overview: Mutual TLS Between Workloads (Playground)

This is a playground, not a lab. It starts a fresh kind cluster (Kubernetes v1.35.0) with Istio 1.30.7 in sidecar mode, creates the example workloads and waits. There is no task, no `astrona submit` and no pass or fail.

Connect to it first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-playground-040-01)"
```

## What is in the cluster

| Namespace | Object | What it is |
| --- | --- | --- |
| `starfleet` | Deployment `probe` and Service `probe` | A small HTTP server (podinfo) on port 9898, with a sidecar |
| `starfleet` | Pods `shuttle` and `scout` | Client pods with `curl` and a sidecar, each with its own service account |
| `outpost` | Pod `drifter` | A client pod with `curl` and no sidecar |

## Practice tasks

- List the containers of each pod and find the pods that have an `istio-proxy` container.
- Send a request to `probe` from `shuttle` and from `drifter` and note that both work in the default mode.
- Write a namespace-wide PeerAuthentication in strict mode to a file and apply it.
- Repeat both requests and compare the results.
- Read the log of the `istio-proxy` container of `probe` after the change.
- Change the mode to `PERMISSIVE` and watch `drifter` work again.
