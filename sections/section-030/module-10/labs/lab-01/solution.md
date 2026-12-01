# Terminate TLS On A Gateway: Solution

Connect to the cluster first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-lab-030-01-01)"
```

## Step 1: Check the starting state

```sh
kubectl get gatewayclass eg
kubectl -n starfleet get secret bridge-tls
```

## Step 2: Write the Gateway and the route

Save this as `bridge.yaml`:

```yaml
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

## Step 3: Read the status

```sh
kubectl -n starfleet describe gateway bridge
kubectl -n starfleet get httproute bridge -o jsonpath='{.status.parents[*].conditions}'
```

The Gateway must be `Programmed`, the listener `ResolvedRefs` must be true and the route must be `Accepted`.

## Step 4: Test over HTTPS

```sh
ADDR=$(kubectl -n envoy-gateway-system get svc -l gateway.envoyproxy.io/owning-gateway-name=bridge,gateway.envoyproxy.io/owning-gateway-namespace=starfleet -o jsonpath='{.items[0].spec.clusterIP}')
kubectl -n starfleet exec shuttle -- curl -sk -m 8 --resolve bridge.example.test:443:$ADDR -o /dev/null -w '%{http_code}\n' https://bridge.example.test/healthz
```

The request must print 200. Submit with `astrona submit -c sections/section-030/module-10/labs/lab-01`, then remove the environment with `astrona destroy ats-086-lab-030-01-01`.

## Common pitfalls

> [!WARNING]
> The Gateway takes some seconds to become programmed because the controller starts a proxy pod first. Wait and read the conditions before you change anything.
