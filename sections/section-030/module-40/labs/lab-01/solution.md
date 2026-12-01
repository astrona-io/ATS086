# Validate A Backend Certificate With BackendTLSPolicy — Solution

You solve this lab with a CA ConfigMap, a BackendTLSPolicy and a new port on the route. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: look at the starting state

```sh
kubectl -n starfleet-086-030-04-01 get service probe -o jsonpath='{range .spec.ports[*]}{.name}={.port}{"\n"}{end}'
kubectl -n starfleet-086-030-04-01 get secret probe-tls -o jsonpath='{.data}' | tr ',' '\n'
kubectl -n starfleet-086-030-04-01 get httproute bridge -o jsonpath='{.spec.rules[0].backendRefs}{"\n"}'
```

The Service has the ports `http` and `https`, the Secret has the keys `ca.crt`, `tls.crt` and `tls.key`, and the route still uses port 9898.

## Step 2: put the CA in a ConfigMap (check `ca-configmap`)

A BackendTLSPolicy reads the CA from a ConfigMap, not from a Secret, and expects it in the key `ca.crt`. Copy the CA out of the Secret:

```sh
kubectl -n starfleet-086-030-04-01 get secret probe-tls -o go-template='{{index .data "ca.crt" | base64decode}}' > ca.crt
kubectl -n starfleet-086-030-04-01 create configmap probe-ca --from-file=ca.crt=ca.crt
```

## Step 3: create the BackendTLSPolicy (check `policy-accepted`)

The policy attaches to the Service, and `sectionName` names the Service port, so only port 9899 uses TLS. `validation.hostname` is the name the proxy sends as SNI and checks in the backend certificate. `caCertificateRefs` names the CA to trust.

Save this as `backendtlspolicy-probe-tls.yaml`:

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: BackendTLSPolicy
metadata:
  name: probe-tls
  namespace: starfleet-086-030-04-01
spec:
  targetRefs:
  - group: ""
    kind: Service
    name: probe
    sectionName: https
  validation:
    caCertificateRefs:
    - group: ""
      kind: ConfigMap
      name: probe-ca
    hostname: probe.internal.test
```

Apply it:

```sh
kubectl apply -f backendtlspolicy-probe-tls.yaml
```

## Step 4: send the route to the HTTPS port (check `route-uses-https-port`)

Save this as `httproute-bridge.yaml`:

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: bridge
  namespace: starfleet-086-030-04-01
spec:
  parentRefs:
  - name: bridge
  hostnames:
  - bridge.example.test
  rules:
  - backendRefs:
    - name: probe
      port: 9899
```

Apply it and read the policy status. The Gateway is the ancestor, so the status appears once a route through it uses the targeted port:

```sh
kubectl apply -f httproute-bridge.yaml
kubectl -n starfleet-086-030-04-01 get backendtlspolicy probe-tls -o jsonpath='{range .status.ancestors[0].conditions[*]}{.type}={.status}{"\n"}{end}'
```

`Accepted` must be `True`.

## Step 5: test through the Gateway (check `backend-tls-works`)

```sh
PROXY_IP=$(kubectl -n envoy-gateway-system get service -l gateway.envoyproxy.io/owning-gateway-name=bridge,gateway.envoyproxy.io/owning-gateway-namespace=starfleet-086-030-04-01 -o jsonpath='{.items[0].spec.clusterIP}')
kubectl -n starfleet-086-030-04-01 exec shuttle -- curl -sS -o /dev/null -w '%{http_code}\n' --resolve "bridge.example.test:80:$PROXY_IP" http://bridge.example.test/healthz
```

The command must print `200`. The client talks plain HTTP to the Gateway, and the proxy opens a TLS connection to port 9899 and checks the certificate.

## Step 6: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> `sectionName` in a BackendTLSPolicy is the Service port name (`https`), not the number.
>
> A host name that does not match the backend certificate makes the proxy reject the backend, and the route returns 503.
>
> Changing the route to 9899 without the policy sends plain HTTP to a TLS port, which fails too. You need both.
