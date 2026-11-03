# Overview: Pod Identity With ServiceAccount Tokens And RBAC (Playground)

This is a playground, not a lab. It starts a fresh two-node kind cluster (Kubernetes v1.35.0) with the default network plugin, creates the example workloads, and waits. There is no task, no `astrona submit` and no pass or fail.

Connect to it first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-playground-040-03)"
```

## What is in the cluster

| Namespace | Object | What it is |
| --- | --- | --- |
| `starfleet` | ServiceAccount and Pod `shuttle` | A client pod with `curl`, running as the ServiceAccount `shuttle` |
| `starfleet` | ServiceAccount and Pod `scout` | A client pod with `curl`, running as the ServiceAccount `scout` |
| `outpost` | Namespace | A second namespace for permission tests |

No Role or RoleBinding exists at the start.

## Practice tasks

- Print the identity of `shuttle` with `kubectl auth whoami --as`.
- List the files of the token directory in the `shuttle` pod.
- Call the API server from the pod with the mounted token and read the status code.
- Create a Role and a RoleBinding and repeat the request.
- Create a pod with `automountServiceAccountToken: false` and look for the token directory.