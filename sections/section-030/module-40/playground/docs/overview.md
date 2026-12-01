# Overview: Backend TLS, Passthrough And Client Certificates (Playground)

This is a playground, not a lab. It starts a fresh kind cluster (Kubernetes v1.37.0) with Envoy Gateway v1.10.0, creates two certificate authorities, the example workloads and a Gateway, and waits. There is no task, no `astrona submit` and no pass or fail.

Connect to it first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use. The second line stops if `kubectl` points at another cluster:

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-playground-030-04)"
test "$(kubectl config current-context)" = "kind-astro-ats-086-playground-030-04" || exit 1
```

## What is in the cluster

| Namespace | Object | What it is |
| --- | --- | --- |
| cluster | GatewayClass `eg` | Tells Envoy Gateway to manage Gateways of this class |
| `envoy-gateway-system` | EnvoyProxy `edge-proxy` | Gives each proxy Service a cluster IP address |
| `starfleet` | Deployment and Service `probe` | podinfo with port `http` (9898) and port `https` (9899) |
| `starfleet` | Secret `probe-tls` | The backend certificate for `probe.internal.test` and `vault.example.test`, and the CA that signed it in `ca.crt` |
| `starfleet` | Secret `bridge-tls` | The certificate of the Gateway listener for `bridge.example.test` |
| `starfleet` | Secret `crew-ca` | The CA certificate that signs client certificates, in `ca.crt` |
| `starfleet` | Pod `shuttle` | A client pod with `curl`; its client certificate, key and the server CA are in `/etc/shuttle` |
| `starfleet` | Gateway `bridge` and HTTPRoute `bridge` | An HTTPS listener named `https` on port 443, and a route to `probe` port 9898 |

## Look at the starting state

Store the address of the proxy Service and send one request through the Gateway. The `--cacert` option makes `curl` trust the lab CA:

```sh
ADDRESS="$(kubectl -n envoy-gateway-system get svc -l gateway.envoyproxy.io/owning-gateway-name=bridge,gateway.envoyproxy.io/owning-gateway-namespace=starfleet -o jsonpath='{.items[0].spec.clusterIP}')"
kubectl -n starfleet exec shuttle -- curl -s -m 8 --cacert /etc/shuttle/ca.crt --resolve bridge.example.test:443:"$ADDRESS" -o /dev/null -w '%{http_code}\n' https://bridge.example.test/healthz
```

## Practice tasks

- Create the ConfigMap `probe-ca` from the `ca.crt` key of `probe-tls`, point the route at port 9899 and add a BackendTLSPolicy for the port `https`.
- Change `validation.hostname` to a name that is not in the backend certificate and watch the request fail.
- Create a second Gateway with a `TLS` listener in `Passthrough` mode and a TLSRoute for `vault.example.test`.
- Create the ConfigMap `client-ca` from the Secret `crew-ca` and require client certificates on the Gateway `bridge`.
- Send a request without `--cert` and with `--cert /etc/shuttle/tls.crt --key /etc/shuttle/tls.key`.

## Common pitfalls

> [!WARNING]
> - **Putting the CA in a Secret for BackendTLSPolicy or frontend validation.** Both read a ConfigMap with the key `ca.crt`.
> - **Testing without `--resolve`.** The example host names do not exist in DNS.
