# Pass TLS Through To A Backend With TLSRoute — Solution

You solve this lab with a Passthrough listener and a TLSRoute. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: look at the starting state

```sh
kubectl -n starfleet-086-030-04-02 get gateway bridge -o jsonpath='{range .spec.listeners[*]}{.name} {.protocol} {.port}{"\n"}{end}'
kubectl api-resources --api-group=gateway.networking.k8s.io | grep -i tlsroute
```

The Gateway has only `http`, and the cluster knows the kind TLSRoute.

## Step 2: add the Passthrough listener (check `tls-listener`)

With the TLS mode `Passthrough`, the proxy does not end the TLS connection. It reads only the SNI name from the client's first message and forwards the encrypted bytes. So the listener uses the protocol TLS and has no `certificateRefs`. Apply the whole Gateway with both listeners.

Save this as `gateway-bridge.yaml`:

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: bridge
  namespace: starfleet-086-030-04-02
spec:
  gatewayClassName: eg
  listeners:
  - name: http
    protocol: HTTP
    port: 80
    hostname: bridge.example.test
    allowedRoutes:
      namespaces:
        from: Same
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
kubectl apply -f gateway-bridge.yaml
```

## Step 3: create the TLSRoute (check `tlsroute-accepted`)

An HTTPRoute cannot attach to a TLS listener, because the proxy never sees the HTTP request. A TLSRoute matches on the SNI host name and sends the connection to a backend.

Save this as `tlsroute-vault.yaml`:

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: TLSRoute
metadata:
  name: vault
  namespace: starfleet-086-030-04-02
spec:
  parentRefs:
  - name: bridge
    sectionName: tls
  hostnames:
  - vault.example.test
  rules:
  - backendRefs:
    - name: probe
      port: 9899
```

Apply it and read the route status:

```sh
kubectl apply -f tlsroute-vault.yaml
kubectl -n starfleet-086-030-04-02 get tlsroute vault -o jsonpath='{range .status.parents[0].conditions[*]}{.type}={.status}{"\n"}{end}'
```

`Accepted` and `ResolvedRefs` must be `True`.

## Step 4: test the passthrough (check `passthrough-works`)

The certificate that curl checks now comes from `probe` itself, so the lab CA in `/etc/vault-ca` must trust it:

```sh
PROXY_IP=$(kubectl -n envoy-gateway-system get service -l gateway.envoyproxy.io/owning-gateway-name=bridge,gateway.envoyproxy.io/owning-gateway-namespace=starfleet-086-030-04-02 -o jsonpath='{.items[0].spec.clusterIP}')
kubectl -n starfleet-086-030-04-02 exec shuttle -- curl -sS -o /dev/null -w '%{http_code}\n' --cacert /etc/vault-ca/ca.crt --resolve "vault.example.test:443:$PROXY_IP" https://vault.example.test/healthz
```

The command must print `200`.

## Step 5: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> Do not use the protocol HTTPS with `Passthrough`. Envoy Gateway supports Passthrough on TLS listeners, and HTTPRoutes cannot read encrypted traffic.
>
> Do not add `certificateRefs` to a Passthrough listener. The backend presents its own certificate.
>
> Passthrough routes by SNI only. A client that connects by IP address without `--resolve` sends no matching name and gets no route.
