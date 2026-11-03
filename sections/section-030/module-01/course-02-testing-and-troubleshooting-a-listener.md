---
draft: true
exam_objectives:
- Managing TLS Certificates for Gateway API
---
# Testing And Troubleshooting A Listener

A Gateway can look correct in the YAML and still serve nothing. The controller reports its work in status fields, and a client test shows what a real user would see. This part shows how to read both and how to find the common faults.

## Read the status first

Each Gateway has conditions on the Gateway itself and on each listener. Print them:

```sh
kubectl -n starfleet get gateway bridge
kubectl -n starfleet describe gateway bridge
```

The important conditions are:

- `Accepted` says that the controller accepted the Gateway and its class.
- `Programmed` says that the data plane is configured and ready to serve.
- On a listener, `ResolvedRefs` says that all references in the listener are valid. A missing or invalid certificate Secret makes it false, and the reason `InvalidCertificateRef` names the problem. A cross-namespace reference without a grant gives the reason `RefNotPermitted`.

The route has its own conditions, one set for each parent:

```sh
kubectl -n starfleet get httproute bridge -o jsonpath='{.status.parents[*].conditions}'
```

`Accepted` on the route says that the listener took it. `ResolvedRefs` says that the backend Services exist. A route with `Accepted` false and the reason `NoMatchingListenerHostname` has hostnames that do not intersect with the listener.

## Find the proxy Service

Envoy Gateway creates the Service of the proxy in `envoy-gateway-system`. Find it by its labels and read its cluster address:

```sh
kubectl -n envoy-gateway-system get svc \
  -l gateway.envoyproxy.io/owning-gateway-name=bridge,gateway.envoyproxy.io/owning-gateway-namespace=starfleet
```

In a cluster without a cloud load balancer, the external address of this Service stays pending. This does not matter for the test: the cluster address of the Service works from any pod.

## Test from inside the cluster

The test must use the real host name, because the listener matches it. The host name `bridge.example.test` does not resolve in DNS, so use the option `--resolve` of `curl` to map the name to the address of the Service:

```sh
ADDR=$(kubectl -n envoy-gateway-system get svc \
  -l gateway.envoyproxy.io/owning-gateway-name=bridge,gateway.envoyproxy.io/owning-gateway-namespace=starfleet \
  -o jsonpath='{.items[0].spec.clusterIP}')
kubectl -n starfleet exec shuttle -- curl -sk -m 8 --resolve bridge.example.test:443:$ADDR \
  -o /dev/null -w '%{http_code}\n' https://bridge.example.test/healthz
```

The option `-k` accepts a certificate that the client does not trust. The certificate in the Secret is self-signed, so without `-k` the client reports a verification error. In a real cluster, the client would trust the issuer and would not use `-k`.

With `-v`, `curl` prints the certificate details, including the subject and the issuer. Use this to check that the proxy presents the certificate that you expect and not a default one:

```sh
kubectl -n starfleet exec shuttle -- curl -skv -m 8 --resolve bridge.example.test:443:$ADDR https://bridge.example.test/healthz 2>&1 | grep -i -E 'subject|issuer'
```

## Encryption towards the backend

With `Terminate`, the hop from the proxy to the pod is plain. If a policy requires encryption on that hop too, the Gateway API offers a BackendTLSPolicy. It targets a Service, names the host name that the backend certificate must have and names the certificate authority that the proxy must trust, in a ConfigMap. The backend must then serve TLS on its own port. This is a second TLS session, separate from the client-facing one.

## A fault list

These are the faults that appear most often:

- **The listener condition `ResolvedRefs` is false with `InvalidCertificateRef`.** The Secret does not exist in that namespace, has the wrong type or lacks `tls.crt` or `tls.key`.
- **`RefNotPermitted`.** The Secret is in another namespace and no ReferenceGrant allows the Gateway to use it.
- **The handshake fails.** The client sent a server name that matches no listener, for example because `--resolve` was used with an address but the URL has the address and not the name.
- **The request returns 404.** The route does not match: the hostname, the path or the parent reference is wrong.
- **The request returns 503.** The route matches, but the backend has no ready pods.
- **The Gateway is not `Programmed`.** The GatewayClass is not accepted, or the controller is not running.

## Reading the proxy log

When the status looks right and the traffic still fails, read the log of the proxy pod in `envoy-gateway-system`. It shows each request with its response code and, for failed requests, a flag that names the reason. Read the log of the controller pod in the same namespace when the Gateway never becomes `Programmed`.

## What you know now

You can read the Gateway, listener and route conditions, find the proxy Service by its labels and run an HTTPS request from inside the cluster with `--resolve`. You know the six faults and the signs that each one leaves.

## Common pitfalls

- Testing with the IP address in the URL. The listener needs the host name.
- Using `-k` in a test and forgetting that real clients verify the certificate.
- Reading only the Gateway condition and not the listener condition.
- Waiting for an external address in a cluster that has no load balancer.
