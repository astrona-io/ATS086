# Overview: Redirects And Several Certificates (Playground)

This is a playground, not a lab. It starts a fresh kind cluster (Kubernetes v1.37.0) with Envoy Gateway v1.10.0, creates the example workloads and a Gateway, and waits. There is no task, no `astrona submit` and no pass or fail.

Connect to it first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use. The second line stops if `kubectl` points at another cluster:

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-playground-030-03)"
test "$(kubectl config current-context)" = "kind-astro-ats-086-playground-030-03" || exit 1
```

## What is in the cluster

| Namespace | Object | What it is |
| --- | --- | --- |
| cluster | GatewayClass `eg` | Tells Envoy Gateway to manage Gateways of this class |
| `envoy-gateway-system` | EnvoyProxy `edge-proxy` | Gives each proxy Service a cluster IP address |
| `starfleet` | Deployment `probe` and Service `probe` | A small HTTP server (podinfo) on port 9898 |
| `starfleet` | Pod `shuttle` | A client pod with `curl` |
| `starfleet` | Secrets `bridge-tls` and `scout-tls` | Self-signed certificates for `bridge.example.test` and `scout.example.test` |
| `starfleet` | Gateway `bridge` and HTTPRoute `bridge` | An HTTPS listener named `https` on port 443, and a route bound to it |

## Look at the starting state

List the listeners of the Gateway and the status of their certificates:

```sh
kubectl -n starfleet get gateway bridge -o jsonpath='{range .status.listeners[*]}{.name}{" "}{.conditions[?(@.type=="ResolvedRefs")].status}{"\n"}{end}'
```

## Practice tasks

- Add an `http` listener on port 80 and a route with a `RequestRedirect` filter bound to it with `sectionName`.
- Request the HTTP address from `shuttle` with `--resolve` and read the status code and `redirect_url`.
- Change the status code of the redirect from `301` to `302` and request again.
- Add a second HTTPS listener for `scout.example.test` with the Secret `scout-tls`.
- Read the served certificate with `openssl s_client -servername` through a port-forward.

## Common pitfalls

> [!WARNING]
> - **A route without `sectionName`.** It attaches to every listener, so the redirect also catches HTTPS requests.
> - **Testing without `--resolve`.** The example host names do not exist in DNS.
