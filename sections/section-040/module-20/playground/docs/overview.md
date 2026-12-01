# Overview: Authorizing Workload Identity (Playground)

This is a playground, not a lab. It starts a fresh kind cluster (Kubernetes v1.35.0) with Istio 1.30.7 in sidecar mode, enables strict mutual TLS in `starfleet`, creates the example workloads and waits. There is no task, no `astrona submit` and no pass or fail.

Connect to it first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-playground-040-02)"
```

## What is in the cluster

| Namespace | Object | What it is |
| --- | --- | --- |
| `starfleet` | Deployment `probe` and Service `probe` | A small HTTP server (podinfo) on port 9898, with a sidecar |
| `starfleet` | Pods `shuttle` and `scout` | Client pods with a sidecar and the service accounts `shuttle` and `scout` |
| `outpost` | Pod `drifter` | A client pod with no sidecar |

## Practice tasks

- Send a request to `probe` from `shuttle` and from `scout` and note that both work.
- Write an ALLOW policy that names only the identity of `shuttle`, apply it, and repeat the requests.
- Read the log of the `istio-proxy` container of `probe` after a denied request.
- Add a method to the rule and send a `POST` request from `shuttle`.
- Write a DENY policy for `scout` and an ALLOW policy for the namespace, and compare the result.
- Delete the policies and check that the default is restored.
