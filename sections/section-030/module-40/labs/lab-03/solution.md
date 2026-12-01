# Require Client Certificates At The Gateway — Solution

You solve this lab by adding client certificate validation to the Gateway. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: look at the starting state

```sh
kubectl -n starfleet-086-030-04-03 get configmap client-ca -o jsonpath='{.data.ca\.crt}' | head -1
PROXY_IP=$(kubectl -n envoy-gateway-system get service -l gateway.envoyproxy.io/owning-gateway-name=bridge,gateway.envoyproxy.io/owning-gateway-namespace=starfleet-086-030-04-03 -o jsonpath='{.items[0].spec.clusterIP}')
kubectl -n starfleet-086-030-04-03 exec shuttle -- curl -sS -o /dev/null -w '%{http_code}\n' --cacert /etc/bridge-ca/ca.crt --resolve "bridge.example.test:443:$PROXY_IP" https://bridge.example.test/healthz
```

Today any client gets `200`, with or without a certificate.

## Step 2: add frontend validation (check `frontend-validation`)

`spec.tls.frontend.default.validation` applies to every HTTPS listener of the Gateway. `caCertificateRefs` names the CA that must have signed the client certificate. `AllowValidOnly`, the default mode, closes the connection when the client sends no certificate or an invalid one. `AllowInsecureFallback` would let such clients through. Apply the whole Gateway again with the new `tls` block.

Save this as `gateway-bridge.yaml`:

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: bridge
  namespace: starfleet-086-030-04-03
spec:
  gatewayClassName: eg
  tls:
    frontend:
      default:
        validation:
          caCertificateRefs:
          - group: ""
            kind: ConfigMap
            name: client-ca
          mode: AllowValidOnly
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

```sh
kubectl -n starfleet-086-030-04-03 wait --for=condition=Programmed gateway/bridge --timeout=120s
kubectl -n starfleet-086-030-04-03 get gateway bridge -o jsonpath='{range .status.listeners[0].conditions[*]}{.type}={.status} {.reason}{"\n"}{end}'
```

`ResolvedRefs=False` with the reason `InvalidCACertificateRef` means the ConfigMap is missing or has no key `ca.crt`.

## Step 4: test both clients (checks `client-without-cert-rejected` and `client-with-cert-works`)

```sh
kubectl -n starfleet-086-030-04-03 exec shuttle -- curl -sS -o /dev/null -w '%{http_code}\n' --cacert /etc/bridge-ca/ca.crt --resolve "bridge.example.test:443:$PROXY_IP" https://bridge.example.test/healthz
kubectl -n starfleet-086-030-04-03 exec shuttle -- curl -sS -o /dev/null -w '%{http_code}\n' --cacert /etc/bridge-ca/ca.crt --cert /etc/shuttle-client/tls.crt --key /etc/shuttle-client/tls.key --resolve "bridge.example.test:443:$PROXY_IP" https://bridge.example.test/healthz
```

The first command fails with a TLS error and prints `000`. The second prints `200`.

## Step 5: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> `--cacert` and `--cert` do different jobs: `--cacert` lets curl trust the server, and `--cert` with `--key` proves the client. Mutual TLS needs both.
>
> The client CA goes in a ConfigMap with the key `ca.crt`, like a BackendTLSPolicy, not in a Secret.
>
> `AllowInsecureFallback` lets clients without a certificate through, and the Gateway reports the condition `InsecureFrontendValidationMode`. The task needs `AllowValidOnly`.
