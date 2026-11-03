# Overview: NetworkPolicy Model And Default Deny (Playground)

This is a playground, not a lab. It starts a fresh two-node kind cluster (Kubernetes v1.35.0) with Cilium 1.20.2 as the network plugin, creates the example workloads, and waits. There is no task, no `astrona submit` and no pass or fail.

Connect to it first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-playground-010-01)"
```

## What is in the cluster

| Namespace | Object | What it is |
| --- | --- | --- |
| `starfleet` | Deployment `probe` and Service `probe` | A small HTTP server (podinfo) on port 9898 |
| `starfleet` | Pod `shuttle` | A client pod with `curl`, in the same namespace as `probe` |
| `outpost` | Pod `drifter` | A client pod with `curl`, in another namespace |

No NetworkPolicy exists at the start.

## Practice tasks

- Request `http://probe.starfleet:9898/healthz` from `shuttle` and from `drifter`. Both succeed.
- Create a NetworkPolicy named `default-deny-ingress` with an empty `podSelector` in `starfleet`. Repeat both requests and compare the results.
- Create a policy that allows only pods with the label `app: shuttle` to reach pods with the label `app: probe` on TCP 9898. Check that `drifter` still fails.
- Delete the allow policy and observe that the default deny stays in force.
- Run `kubectl -n starfleet describe networkpolicy` and read how the selectors and rules are printed.
