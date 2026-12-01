# TLS Passthrough With TLSRoute

With re-encryption, the Gateway still decrypts every request in the middle. Some backends must not allow that. The backend may need to keep its private key to itself, or a rule may say that only the backend may see the plain data. In passthrough mode, the Gateway does not decrypt the traffic at all. It reads the SNI (Server Name Indication) name from the first message of the TLS handshake and sends the encrypted bytes to the backend that serves that name.

## What the Gateway can and cannot see

In passthrough mode, the proxy sees only the TCP connection and the SNI name. It does not see the HTTP method, the path or the headers, because they are encrypted. This has three effects:

- The route can match on the host name only. There are no path or header matches and no filters such as redirects.
- The backend sends its own certificate. The client checks that certificate, not one from the Gateway.
- The listener has no `certificateRefs`, because the Gateway never ends TLS.

An HTTPRoute cannot attach to a passthrough listener, because it needs the HTTP request. The route kind for passthrough is TLSRoute.

![Diagram: the passthrough proxy reads only the SNI name and forwards the encrypted bytes to probe port 9899](images/tls-passthrough.svg)

The diagram shows what the proxy reads from the connection and where TLS ends.

## A passthrough listener

A passthrough listener uses `protocol: TLS` and `tls.mode: Passthrough`. Put it on its own Gateway named `airlock`, so it does not share a port with the HTTPS listener of `bridge`.

Save this as `gateway-airlock.yaml`:

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: airlock
  namespace: starfleet
spec:
  gatewayClassName: eg
  listeners:
  - name: tls
    protocol: TLS
    port: 443
    hostname: vault.example.test
    tls:
      mode: Passthrough
    allowedRoutes:
      namespaces:
        from: Same
```

Apply it:

```sh
kubectl apply -f gateway-airlock.yaml
```

Then check the result. The Gateway must report `Programmed` as `True` once Envoy Gateway has created its proxy:

```sh
kubectl -n starfleet wait --for=condition=Programmed gateway/airlock --timeout=120s
```

## A TLSRoute

A TLSRoute (`gateway.networking.k8s.io/v1`) attaches to a `TLS` listener and sends connections to a backend. `hostnames` is required and holds the SNI names that the route serves. Each rule holds `backendRefs` and no matches.

Save this as `tlsroute-vault.yaml`:

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: TLSRoute
metadata:
  name: vault
  namespace: starfleet
spec:
  parentRefs:
  - name: airlock
    sectionName: tls
  hostnames:
  - vault.example.test
  rules:
  - backendRefs:
    - name: probe
      port: 9899
```

Apply it:

```sh
kubectl apply -f tlsroute-vault.yaml
```

Then check that the Gateway accepted the route:

```sh
kubectl -n starfleet get tlsroute vault -o jsonpath='{.status.parents[0].conditions[?(@.type=="Accepted")].status}{"\n"}'
```

The command prints `True`.

## Test the passthrough

Store the address of the proxy Service of `airlock`, then send a request for `vault.example.test`. The option `--cacert` makes `curl` trust the playground CA that signed the backend certificate:

```sh
VAULT="$(kubectl -n envoy-gateway-system get svc -l gateway.envoyproxy.io/owning-gateway-name=airlock,gateway.envoyproxy.io/owning-gateway-namespace=starfleet -o jsonpath='{.items[0].spec.clusterIP}')"
kubectl -n starfleet exec shuttle -- curl -s -m 8 --cacert /etc/shuttle/ca.crt --resolve vault.example.test:443:"$VAULT" -o /dev/null -w '%{http_code}\n' https://vault.example.test/healthz
```

The command prints `200`. The Gateway has no certificate for `vault.example.test`. The certificate that `curl` checked came from `probe`: it is the certificate in the Secret `probe-tls`, which lists `vault.example.test` among its names. This proves that TLS ended at the backend, not at the Gateway.

Now send the same request with the SNI name `bridge.example.test` to the `airlock` address. No route on `airlock` serves that name, so the proxy closes the connection and `curl` reports an error instead of a status code.

## Choose the right mode

Each mode has a cost. Passthrough keeps the private key on the backend and the data encrypted from end to end. In return, the Gateway cannot route by path, add headers, redirect, or check client certificates, and each backend must manage its own certificate. Re-encryption gives you all the HTTP features and still encrypts the hop to the backend, but the Gateway sees the plain data. Terminate is the simplest and is fine when the hop inside the cluster is trusted.

You now know how to route encrypted traffic by name without decrypting it. The open question is how the Gateway can check who the client is before it lets a request in.

## Common pitfalls

> [!WARNING]
> - **Using `protocol: HTTPS` for passthrough.** Passthrough needs `protocol: TLS`. An HTTPS listener ends TLS on the Gateway.
> - **Adding `certificateRefs` to a passthrough listener.** The Gateway never ends TLS, so it has no use for a certificate.
> - **Attaching an HTTPRoute to a `TLS` listener.** It is not accepted. Use a TLSRoute.
> - **Leaving out `hostnames` on a TLSRoute.** The field is required, because the SNI name is the only thing the proxy can route on.
> - **A backend certificate without the SNI name.** The client checks the backend certificate, so it must list the name the client asked for.
