# Issue A Gateway Certificate With cert-manager: Solution

Connect to the cluster first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-lab-030-02-01)"
```

## Step 1: Check the starting state

```sh
kubectl get clusterissuer starfleet-ca
kubectl -n starfleet get certificate,secret
```

The issuer is ready, and no Certificate exists.

## Step 2: Write the Gateway and the route

The annotation names the ClusterIssuer. The listener needs a hostname and a Secret name, because cert-manager builds the Certificate from them. Save this as `bridge.yaml`:

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: bridge
  namespace: starfleet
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

## Step 3: Follow the chain

```sh
kubectl -n starfleet get certificate,certificaterequest
kubectl -n starfleet get secret bridge-tls
kubectl -n starfleet describe gateway bridge
```

The Certificate becomes ready, the Secret appears and the listener references resolve.

## Step 4: Test over HTTPS

```sh
ADDR=$(kubectl -n envoy-gateway-system get svc -l gateway.envoyproxy.io/owning-gateway-name=bridge,gateway.envoyproxy.io/owning-gateway-namespace=starfleet -o jsonpath='{.items[0].spec.clusterIP}')
kubectl -n starfleet exec shuttle -- curl -skv -m 8 --resolve bridge.example.test:443:$ADDR -o /dev/null https://bridge.example.test/healthz 2>&1 | grep -i -E 'issuer|HTTP/'
```

The output shows the issuer `starfleet-ca` and a `200` status. Submit with `astrona submit -c sections/section-030/module-20/labs/lab-01`, then remove the environment with `astrona destroy ats-086-lab-030-02-01`.

## Common pitfalls

> [!WARNING]
> If no Certificate appears, cert-manager may have started without Gateway API support, or the listener has no hostname. Read the events of the Gateway.
