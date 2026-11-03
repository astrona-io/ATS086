# Overview: Selecting Peers And Ports (Playground)

This is a playground, not a lab. It starts a fresh two-node kind cluster (Kubernetes v1.35.0) with Cilium 1.20.2 as the network plugin, creates the example workloads, and waits. There is no task, no `astrona submit` and no pass or fail.

Connect to it first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-playground-010-02)"
```

## What is in the cluster

| Namespace | Object | What it is |
| --- | --- | --- |
| `starfleet` | Deployments and Services `probe` and `ledger` | Two HTTP servers (podinfo) on port 9898 |
| `starfleet` | Pod `shuttle` | A client pod with `curl` |
| `outpost` | Pod `drifter` | A client pod with `curl`, in another namespace |

No NetworkPolicy exists at the start.

## Practice tasks

- Print the namespace labels with `kubectl get namespace --show-labels` and find `kubernetes.io/metadata.name`.
- Write a policy for `probe` that allows `drifter` from `outpost` with one list item that holds both selectors. Then split it into two items and describe what changed.
- Write an egress policy for `shuttle` that allows `probe` on TCP 9898 only. Observe that `curl http://probe.starfleet:9898` fails on name resolution.
- Add the DNS rule for `kube-dns` on port 53 and repeat the request. Check that `ledger` stays blocked.
