# Use A Certificate From Another Namespace — Solution

You solve this lab with a Certificate in the vault namespace, a ReferenceGrant next to it and a Gateway that points across namespaces. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: look at the starting state

```sh
kubectl get clusterissuer starfleet-ca
kubectl -n starfleet-086-030-02-02 get httproute,deployment,pod
kubectl -n vault-086-030-02-02 get all,secret
```

The ClusterIssuer is ready, the route waits for its Gateway, and `vault-086-030-02-02` is empty.

## Step 2: issue the certificate in the vault namespace (check `certificate-ready-in-vault`)

A Certificate asks cert-manager for a signed certificate and names the Secret to write. It lives where the Secret must live.

Save this as `certificate-bridge-cert.yaml`:

```yaml
apiVersion: cert-manager.io/v1
kind: Certificate
metadata:
  name: bridge-cert
  namespace: vault-086-030-02-02
spec:
  secretName: bridge-tls
  dnsNames:
  - bridge.example.test
  issuerRef:
    name: starfleet-ca
    kind: ClusterIssuer
    group: cert-manager.io
```

Apply it and wait:

```sh
kubectl apply -f certificate-bridge-cert.yaml
kubectl -n vault-086-030-02-02 wait --for=condition=Ready certificate/bridge-cert --timeout=120s
```

## Step 3: allow the cross-namespace reference (check `reference-grant`)

A Gateway may use a Secret from another namespace only when that namespace allows it. A ReferenceGrant does that. It lives in the namespace that owns the Secret, names who may refer (`from`) and what they may refer to (`to`).

Save this as `referencegrant-starfleet-gateways.yaml`:

```yaml
apiVersion: gateway.networking.k8s.io/v1beta1
kind: ReferenceGrant
metadata:
  name: starfleet-gateways
  namespace: vault-086-030-02-02
spec:
  from:
  - group: gateway.networking.k8s.io
    kind: Gateway
    namespace: starfleet-086-030-02-02
  to:
  - group: ""
    kind: Secret
    name: bridge-tls
```

Apply it:

```sh
kubectl apply -f referencegrant-starfleet-gateways.yaml
```

## Step 4: create the Gateway (check `gateway-resolves-secret-in-vault`)

The certificate reference names the namespace of the Secret.

Save this as `gateway-bridge.yaml`:

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: bridge
  namespace: starfleet-086-030-02-02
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
        namespace: vault-086-030-02-02
    allowedRoutes:
      namespaces:
        from: Same
```

Apply it and check the listener:

```sh
kubectl apply -f gateway-bridge.yaml
kubectl -n starfleet-086-030-02-02 wait --for=condition=Programmed gateway/bridge --timeout=120s
kubectl -n starfleet-086-030-02-02 get gateway bridge -o jsonpath='{range .status.listeners[0].conditions[*]}{.type}={.status} {.reason}{"\n"}{end}'
```

`ResolvedRefs` must be `True`. Without the ReferenceGrant it is `False` with the reason `RefNotPermitted`.

## Step 5: test HTTPS from the client (check `https-with-ca-issuer`)

```sh
PROXY_IP=$(kubectl -n envoy-gateway-system get service -l gateway.envoyproxy.io/owning-gateway-name=bridge,gateway.envoyproxy.io/owning-gateway-namespace=starfleet-086-030-02-02 -o jsonpath='{.items[0].spec.clusterIP}')
kubectl -n starfleet-086-030-02-02 exec shuttle -- curl -sS -o /dev/null -w '%{http_code}\n' --cacert /etc/starfleet-ca/ca.crt --resolve "bridge.example.test:443:$PROXY_IP" https://bridge.example.test/healthz
```

The command must print `200`.

## Step 6: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> Create the ReferenceGrant in `vault-086-030-02-02`, the namespace that owns the Secret. A grant in `starfleet-086-030-02-02` allows nothing.
>
> In the grant, `from` needs the namespace of the Gateway, and `to` uses the empty group `""` for a Secret.
>
> Do not copy the Secret into `starfleet-086-030-02-02` to make the error go away. The check rejects a copy, because the key must stay in `vault-086-030-02-02`.
