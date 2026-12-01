# Issue A Gateway Certificate With cert-manager — Solution

You solve this lab with one annotated Gateway; cert-manager does the rest. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: look at the starting state

Check the issuer and the waiting route:

```sh
kubectl get clusterissuer starfleet-ca
kubectl -n starfleet-086-030-02-01 get httproute bridge
kubectl -n starfleet-086-030-02-01 get certificate,secret
```

The ClusterIssuer must show `READY` as `True`. No Certificate exists yet.

## Step 2: create the annotated Gateway (check `gateway-annotated`)

cert-manager's Gateway support watches Gateways. When a Gateway carries the annotation `cert-manager.io/cluster-issuer`, cert-manager reads each listener that has a host name, the TLS mode `Terminate` and a `certificateRefs` entry. It then creates a Certificate with the Secret's name for that host name.

Save this as `gateway-bridge.yaml`:

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: bridge
  namespace: starfleet-086-030-02-01
  annotations:
    cert-manager.io/cluster-issuer: starfleet-ca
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

## Step 3: watch the Certificate (check `certificate-ready`)

```sh
kubectl -n starfleet-086-030-02-01 get certificate bridge-tls -o wide
kubectl -n starfleet-086-030-02-01 wait --for=condition=Ready certificate/bridge-tls --timeout=120s
```

The Certificate is owned by the Gateway. Its issuer is the ClusterIssuer `starfleet-ca`, and its DNS name is `bridge.example.test`.

## Step 4: inspect the Secret (check `secret-is-tls`)

```sh
kubectl -n starfleet-086-030-02-01 get secret bridge-tls -o jsonpath='{.type}{"\n"}'
kubectl -n starfleet-086-030-02-01 get secret bridge-tls -o jsonpath='{.metadata.annotations.cert-manager\.io/issuer-name}{"\n"}'
```

The first command prints `kubernetes.io/tls`, the second `starfleet-ca`.

## Step 5: test HTTPS from the client (check `https-with-ca-issuer`)

The listener had no Secret until cert-manager wrote it. Wait for the Gateway, then call it from `shuttle` with the CA from `starfleet-ca`:

```sh
kubectl -n starfleet-086-030-02-01 wait --for=condition=Programmed gateway/bridge --timeout=120s
PROXY_IP=$(kubectl -n envoy-gateway-system get service -l gateway.envoyproxy.io/owning-gateway-name=bridge,gateway.envoyproxy.io/owning-gateway-namespace=starfleet-086-030-02-01 -o jsonpath='{.items[0].spec.clusterIP}')
kubectl -n starfleet-086-030-02-01 exec shuttle -- curl -sS -o /dev/null -w '%{http_code}\n' --cacert /etc/starfleet-ca/ca.crt --resolve "bridge.example.test:443:$PROXY_IP" https://bridge.example.test/healthz
```

The command must print `200`.

## Step 6: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> Use `cert-manager.io/cluster-issuer` for a ClusterIssuer. `cert-manager.io/issuer` looks for an Issuer in the Gateway's namespace, and none exists there.
>
> Do not create the Certificate yourself. The check needs the Certificate that cert-manager makes from the Gateway.
>
> cert-manager skips a listener without a host name or without `tls.mode: Terminate`, so no Certificate appears.
