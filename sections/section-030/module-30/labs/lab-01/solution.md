# Redirect HTTP To HTTPS On A Gateway: Solution

Connect to the cluster first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-lab-030-03-01)"
```

## Step 1: Add the HTTP listener

Edit the Gateway so that it has both listeners. Save this as `gateway-bridge.yaml`:

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: bridge
  namespace: starfleet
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

## Step 2: Create the redirect route

The field `sectionName` binds the route to the `http` listener. The filter answers by itself, so the rule has no backend. Save this as `httproute-bridge-redirect.yaml`:

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: bridge-redirect
  namespace: starfleet
spec:
  parentRefs:
  - name: bridge
    sectionName: http
  hostnames:
  - bridge.example.test
  rules:
  - filters:
    - type: RequestRedirect
      requestRedirect:
        scheme: https
        statusCode: 301
```

Apply it:

```sh
kubectl apply -f httproute-bridge-redirect.yaml
```

## Step 3: Check both addresses

```sh
ADDRESS="$(kubectl -n envoy-gateway-system get svc -l gateway.envoyproxy.io/owning-gateway-name=bridge,gateway.envoyproxy.io/owning-gateway-namespace=starfleet -o jsonpath='{.items[0].spec.clusterIP}')"
kubectl -n starfleet exec shuttle -- curl -s -m 8 --resolve bridge.example.test:80:"$ADDRESS" -o /dev/null -w '%{http_code} %{redirect_url}\n' http://bridge.example.test/healthz
kubectl -n starfleet exec shuttle -- curl -sk -m 8 --resolve bridge.example.test:443:"$ADDRESS" -o /dev/null -w '%{http_code}\n' https://bridge.example.test/healthz
```

The first command must print 301 and the HTTPS address. The second must print 200.

Submit with `astrona submit -c sections/section-030/module-30/labs/lab-01`, then remove the environment with `astrona destroy ats-086-lab-030-03-01`.

## Common pitfalls

> [!WARNING]
> If the redirect route is not accepted, read its status with kubectl describe. The usual causes are a missing `sectionName`, a host name that the listener does not accept, or a listener that is not yet programmed.
