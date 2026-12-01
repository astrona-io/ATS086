# Testing And Troubleshooting A Listener

A Gateway can look correct in YAML and still serve nothing. The controller reports what it did in status fields. A test request shows what a real user would see. In this part you read both, and you learn the faults that show up most often.

## Read the status first

Before you send a request, check what the controller thinks of your objects. Each Gateway has conditions on the Gateway itself and on each listener.

Print them:

```sh
kubectl -n starfleet describe gateway bridge
```

Three conditions matter most:

- `Accepted` on the Gateway means that the controller accepted the Gateway and its class.
- `Programmed` on the Gateway means that the proxy is configured and ready to serve.
- `ResolvedRefs` on a listener means that every reference in the listener is valid. A missing or broken certificate Secret makes it `False` with the reason `InvalidCertificateRef`. A Secret in another namespace without a grant gives the reason `RefNotPermitted`.

The route has its own conditions, one set for each parent Gateway. Print them:

```sh
kubectl -n starfleet get httproute bridge -o jsonpath='{.status.parents[*].conditions}'
```

`Accepted` on the route means that a listener took the route. `ResolvedRefs` means that the backend Services exist. A route with `Accepted` set to `False` and the reason `NoMatchingListenerHostname` has host names that do not overlap with the listener.

## Find the proxy Service

When the status looks good, you need an address to send the request to. Envoy Gateway creates the proxy Service in `envoy-gateway-system`. Find it by its labels:

```sh
kubectl -n envoy-gateway-system get svc \
  -l gateway.envoyproxy.io/owning-gateway-name=bridge,gateway.envoyproxy.io/owning-gateway-namespace=starfleet
```

By default, Envoy Gateway asks for a Service of type `LoadBalancer`. A `kind` cluster has no load balancer, so such a Service never gets an external address. Envoy Gateway then keeps the Gateway at `Programmed` `False` with the reason `AddressNotAssigned`. For this reason, the playground points the GatewayClass `eg` at an EnvoyProxy object named `edge-proxy`. EnvoyProxy is an Envoy Gateway resource that sets how the proxy runs. This one makes the proxy Service type `ClusterIP`, so the Service gets a cluster address and the Gateway becomes `Programmed`. The cluster address works from any pod.

## Test from inside the cluster

The test must use the real host name, because the listener matches on it. The name `bridge.example.test` does not exist in DNS. The `curl` option `--resolve` solves this. It maps the name to the address of the proxy Service, and `curl` still sends the name in the handshake.

Store the address in a variable, then send the request from `shuttle`:

```sh
GATEWAY_ADDRESS=$(kubectl -n envoy-gateway-system get svc \
  -l gateway.envoyproxy.io/owning-gateway-name=bridge,gateway.envoyproxy.io/owning-gateway-namespace=starfleet \
  -o jsonpath='{.items[0].spec.clusterIP}')
kubectl -n starfleet exec shuttle -- curl -sk -m 8 --resolve bridge.example.test:443:$GATEWAY_ADDRESS \
  -o /dev/null -w '%{http_code}\n' https://bridge.example.test/healthz
```

The command prints `200` when the listener, the route and the backend all work.

The option `-k` tells `curl` to accept a certificate that it does not trust. The certificate in `bridge-tls` is self-signed, so without `-k` the client reports a verification error. A real client would trust the issuer of the certificate and would not need `-k`.

The test also needs to show which certificate the proxy presents. With `-v`, `curl` prints the certificate details, such as the subject and the issuer. Use this to check that the proxy sends your certificate and not a default one:

```sh
kubectl -n starfleet exec shuttle -- curl -skv -m 8 --resolve bridge.example.test:443:$GATEWAY_ADDRESS \
  https://bridge.example.test/healthz 2>&1 | grep -i -E 'subject|issuer'
```

The subject line names `bridge.example.test`.

## Encryption towards the backend

The request you just sent was encrypted only up to the proxy. With `Terminate`, the hop from the proxy to the pod is plain HTTP. If a rule requires encryption on that hop too, the Gateway API offers a BackendTLSPolicy. This policy opens a second TLS session from the proxy to the backend. A later part of this section covers it in depth.

## The most common faults

Most failed tests come from a short list of faults. Each one leaves a clear sign:

- **The listener shows `ResolvedRefs` `False` with `InvalidCertificateRef`.** The Secret does not exist in that namespace, has the wrong type, or lacks `tls.crt` or `tls.key`.
- **The listener shows `RefNotPermitted`.** The Secret is in another namespace, and no ReferenceGrant lets the Gateway use it.
- **The handshake fails.** The client sent a server name that matches no listener. This happens, for example, when the URL holds the IP address instead of the host name.
- **The request returns `404`.** No route matches. The host name, the path or the parent reference is wrong.
- **The request returns `503`.** A route matches, but the backend has no ready pods.
- **The Gateway is not `Programmed`.** The GatewayClass is not accepted, the controller is not running, or the proxy Service has no address.

## Reading the proxy log

Sometimes the status looks right and the traffic still fails. Then read the log of the proxy pod in `envoy-gateway-system`. It lists each request with its response code. For a failed request, it also shows a short flag that names the reason. If the Gateway never becomes `Programmed`, read the log of the `envoy-gateway` controller pod in the same namespace instead.

You can now read the Gateway, listener and route conditions, find the proxy Service by its labels, and send an HTTPS request from inside the cluster with `--resolve`. You also know the common faults and the sign that each one leaves. The status conditions deserve a closer look, because they almost always name the fault before you open a log.

## Common pitfalls

> [!WARNING]
> - **Putting the IP address in the URL.** The listener matches on the host name, so use `--resolve` and keep the name in the URL.
> - **Forgetting that `-k` hides trust problems.** Real clients check the certificate.
> - **Reading only the Gateway conditions.** A listener can fail while the Gateway still shows `Accepted`.
> - **Waiting for an external address in a cluster without a load balancer.** Use a `ClusterIP` proxy Service and test from a pod.
