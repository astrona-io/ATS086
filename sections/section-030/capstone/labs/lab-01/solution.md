# Gateway Certificate Capstone: Solution

Connect to the cluster first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-lab-030-cap)"
```

## Step 1: Plan the objects

The Certificate and its Secret live in `vault`. A Gateway in `starfleet` can use that Secret only when a ReferenceGrant in `vault` allows it. The annotation shortcut creates the Certificate in the Gateway namespace, so the Certificate is written by hand.

## Step 2: Write the four objects

Save this as `bridge.yaml`:

```yaml
apiVersion: cert-manager.io/v1
kind: Certificate
metadata:
  name: bridge-cert
  namespace: vault
spec:
  secretName: bridge-tls
  dnsNames:
  - bridge.example.test
  issuerRef:
    name: starfleet-ca
    kind: ClusterIssuer
    group: cert-manager.io
---
apiVersion: gateway.networking.k8s.io/v1beta1
kind: ReferenceGrant
metadata:
  name: allow-starfleet-gateways
  namespace: vault
spec:
  from:
  - group: gateway.networking.k8s.io
    kind: Gateway
    namespace: starfleet
  to:
  - group: ""
    kind: Secret
---
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: bridge
  namespace: starfleet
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
        namespace: vault
    allowedRoutes:
      namespaces:
        from: Same
---
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: bridge
  namespace: starfleet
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

Apply it:

```sh
kubectl apply -f bridge.yaml
```

## Step 3: Check each object

```sh
kubectl -n vault get certificate,secret
kubectl -n starfleet describe gateway bridge
kubectl -n starfleet get httproute bridge -o jsonpath='{.status.parents[*].conditions}'
```

The Certificate becomes ready, the Secret `bridge-tls` appears in `vault`, the listener condition `ResolvedRefs` is true and the route is accepted.

## Step 4: Test over HTTPS

```sh
ADDR=$(kubectl -n envoy-gateway-system get svc -l gateway.envoyproxy.io/owning-gateway-name=bridge,gateway.envoyproxy.io/owning-gateway-namespace=starfleet -o jsonpath='{.items[0].spec.clusterIP}')
kubectl -n starfleet exec shuttle -- curl -skv -m 8 --resolve bridge.example.test:443:$ADDR -o /dev/null https://bridge.example.test/healthz 2>&1 | grep -i -E 'issuer|HTTP/'
```

The output shows the issuer `starfleet-ca` and a `200` status. Submit with `astrona submit -c sections/section-030/capstone/labs/lab-01`, then remove the environment with `astrona destroy ats-086-lab-030-cap`.

## Common pitfalls

> [!WARNING]
> Without the ReferenceGrant, the listener condition shows `RefNotPermitted`. The grant must be in `vault`, not in `starfleet`.
