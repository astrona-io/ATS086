# Overview: Terminating TLS On A Gateway (Playground)

This is a playground, not a lab. It starts a fresh kind cluster (Kubernetes v1.35.0) with Envoy Gateway v1.9.3, creates the example workloads and waits. There is no task, no `astrona submit` and no pass or fail.

Connect to it first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-playground-030-01)"
```

## What is in the cluster

| Namespace | Object | What it is |
| --- | --- | --- |
| cluster | GatewayClass `eg` | Managed by Envoy Gateway |
| `starfleet` | Deployment `probe` and Service `probe` | A small HTTP server (podinfo) on port 9898 |
| `starfleet` | Pod `shuttle` | A client pod with `curl` |
| `starfleet` | Secret `bridge-tls` | A self-signed certificate for `bridge.example.test` |

## Practice tasks

- Write a Gateway with an HTTPS listener for `bridge.example.test` that uses the Secret `bridge-tls`, save it to a file and apply it.
- Write an HTTPRoute that sends requests to the Service `probe`.
- Read the conditions of the Gateway, the listener and the route.
- Find the proxy Service by its labels and run `curl --resolve` from `shuttle`.
- Change the Secret name to one that does not exist and read the listener condition.
