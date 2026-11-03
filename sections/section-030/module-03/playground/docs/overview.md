# Overview: HTTPS Redirects, Several Hostnames And Certificate Checks (Playground)

This is a playground, not a lab. It starts a fresh two-node kind cluster (Kubernetes v1.35.0) with Envoy Gateway v1.9.3, creates the example workloads and a Gateway, and waits. There is no task, no `astrona submit` and no pass or fail.

Connect to it first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-playground-030-03)"
```

## What is in the cluster

| Namespace | Object | What it is |
| --- | --- | --- |
| cluster | GatewayClass `eg` | Tells Envoy Gateway to manage Gateways of this class |
| `starfleet` | Deployment `probe` and Service `probe` | A small HTTP server (podinfo) on port 9898 |
| `starfleet` | Pod `shuttle` | A client pod with `curl` |
| `starfleet` | Secrets `bridge-tls`, `scout-tls` | Self-signed certificates for `bridge.example.test` and `scout.example.test` |
| `starfleet` | Gateway `bridge` and HTTPRoute `bridge` | An HTTPS listener on port 443 |

## Practice tasks

- Add an `http` listener on port 80 to the Gateway and a route with a `RequestRedirect` filter bound to it by `sectionName`.
- Request the HTTP address with `--resolve` and read the status code and `redirect_url`.
- Add a second HTTPS listener for `scout.example.test` with the Secret `scout-tls`.
- Read the served certificate with `openssl s_client -servername` through a port forward.
- Change the status code of the redirect from 301 to 302 and request again.
