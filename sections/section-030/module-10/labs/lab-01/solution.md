# Terminate TLS On A Gateway — Solution

You solve this lab with one Gateway and one HTTPRoute. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: look at the starting state

Check the class, the Secret and the workloads:

```sh
kubectl get gatewayclass eg
kubectl -n starfleet-086-030-01-01 get secret bridge-tls
kubectl -n starfleet-086-030-01-01 get deployment,service,pod
```

The class must show `ACCEPTED` as `True`. The Secret has the type `kubernetes.io/tls`, so it holds the keys `tls.crt` and `tls.key`.

## Step 2: create the Gateway (check `gateway-https-terminate`)

A listener with the protocol HTTPS and the TLS mode `Terminate` ends the TLS connection at the proxy. The proxy reads the certificate and key from the Secret in `certificateRefs`. The host name limits the listener to `bridge.example.test`, and `from: Same` admits only routes from this namespace.

Save this as `gateway-bridge.yaml`:

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: bridge
  namespace: starfleet-086-030-01-01
spec:
  gatewayClassName: eg
  listeners:
  - name: https
    protocol: HTTPS
    port: 443
    hostname: bridge.example.test
    tls:
      mode: Terminate
      certificateRefs:
      - kind: Secret
        name: bridge-tls
    allowedRoutes:
      namespaces:
        from: Same
```

Apply it:

```sh
kubectl apply -f gateway-bridge.yaml
```

## Step 3: check the Gateway status (check `gateway-programmed`)

Envoy Gateway creates a proxy Deployment and Service for the Gateway. Wait until it reports `Programmed`, then read the listener conditions:

```sh
kubectl -n starfleet-086-030-01-01 wait --for=condition=Programmed gateway/bridge --timeout=120s
kubectl -n starfleet-086-030-01-01 get gateway bridge -o jsonpath='{range .status.listeners[0].conditions[*]}{.type}={.status}{"\n"}{end}'
```

`Accepted`, `ResolvedRefs` and `Programmed` must all be `True`. `ResolvedRefs=False` with the reason `InvalidCertificateRef` means the Secret name, its namespace or its type is wrong.

## Step 4: create the HTTPRoute (check `httproute-accepted`)

Save this as `httproute-bridge.yaml`:

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: bridge
  namespace: starfleet-086-030-01-01
spec:
  parentRefs:
  - name: bridge
  hostnames:
  - bridge.example.test
  rules:
  - backendRefs:
    - name: probe
      port: 9898
```

Apply it and read the route status:

```sh
kubectl apply -f httproute-bridge.yaml
kubectl -n starfleet-086-030-01-01 get httproute bridge -o jsonpath='{range .status.parents[0].conditions[*]}{.type}={.status}{"\n"}{end}'
```

`Accepted` and `ResolvedRefs` must be `True`.

## Step 5: test HTTPS from the client (check `https-request-works`)

Find the address of the proxy Service, then call the host name from `shuttle`. `--resolve` sends the name to that address, so curl still sends `bridge.example.test` as the Server Name Indication (SNI) and checks the certificate against it. `--cacert` trusts the lab CA instead of skipping the check:

```sh
PROXY_IP=$(kubectl -n envoy-gateway-system get service -l gateway.envoyproxy.io/owning-gateway-name=bridge,gateway.envoyproxy.io/owning-gateway-namespace=starfleet-086-030-01-01 -o jsonpath='{.items[0].spec.clusterIP}')
kubectl -n starfleet-086-030-01-01 exec shuttle -- curl -sS -o /dev/null -w '%{http_code}\n' --cacert /etc/bridge-ca/ca.crt --resolve "bridge.example.test:443:$PROXY_IP" https://bridge.example.test/healthz
```

The command must print `200`.

## Step 6: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> Do not test with `curl -k`. It skips the certificate check, so a wrong or missing certificate still looks fine.
>
> Do not leave out the host name on the listener or the route. The check needs `bridge.example.test` on both.
>
> Do not create a second listener or a Secret of your own. The task asks for one listener that uses `bridge-tls`.
