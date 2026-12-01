# Overview: Terminate TLS On A Gateway (Playground)

This is a playground, not a lab. It starts a fresh `kind` cluster that runs Kubernetes v1.37.0 with Envoy Gateway v1.10.0. It creates the example workloads and then waits. There is no task, no `astrona submit` and no pass or fail.

Connect to the cluster first. A kubeconfig is the file that tells `kubectl` which cluster to use and how to log in.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-playground-030-01)"
```

## What is in the cluster

| Namespace | Object | What it is |
| --- | --- | --- |
| cluster | GatewayClass `eg` | The class that Envoy Gateway manages |
| `envoy-gateway-system` | EnvoyProxy `edge-proxy` | Makes the proxy Service type `ClusterIP`, because `kind` has no load balancer |
| `starfleet` | Deployment `probe` and Service `probe` | A small HTTP server (podinfo) on port 9898 |
| `starfleet` | Pod `shuttle` | A client pod with `curl` |
| `starfleet` | Secret `bridge-tls` | A self-signed certificate and key for `bridge.example.test` |

## Things to try

- Write a Gateway with an HTTPS listener for `bridge.example.test` that uses the Secret `bridge-tls`. Save it to a file and apply it.
- Write an HTTPRoute that sends requests to the Service `probe` on port 9898.
- Read the conditions of the Gateway, the listener and the route.
- Find the proxy Service by its labels and send a request from `shuttle` with `curl --resolve`.
- Change the Secret name to one that does not exist, and read the listener condition.
