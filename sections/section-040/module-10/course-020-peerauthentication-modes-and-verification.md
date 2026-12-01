# PeerAuthentication Modes And Verification

A PeerAuthentication tells a sidecar which connections it accepts from its peers. It is a server-side setting. The client side has its own setting in a DestinationRule. This page explains the modes, the three scopes, port-level exceptions and the client side, and shows how to prove the result.

## The modes

The field `spec.mtls.mode` has four values:

- `UNSET` takes the mode from the wider scope. When no scope sets one, the mode is `PERMISSIVE`.
- `PERMISSIVE` accepts mutual TLS and plain connections.
- `STRICT` accepts only mutual TLS. A plain connection is reset.
- `DISABLE` turns mutual TLS off. The sidecar accepts plain connections only.

## The scopes

A PeerAuthentication applies at one of three levels:

- **Mesh.** The policy lives in the root namespace of Istio, `istio-system`, and has no selector. It applies to every workload in the mesh.
- **Namespace.** The policy lives in the namespace it protects and has no selector. Name it `default` by convention. Keep only one such policy per namespace.
- **Workload.** The policy has a `selector` with `matchLabels` and applies only to the matching pods in its namespace.

The most specific scope wins. A workload policy overrides the namespace policy, and the namespace policy overrides the mesh policy. A common pattern is `STRICT` for the namespace with one workload exception during a migration.

![Diagram: three nested scopes, mesh in istio-system, namespace default, and a workload policy with a selector; the narrowest one decides, and portLevelMtls overrides one port](images/peerauthentication-scopes.svg)

## Require strict mode for a namespace

Save this as `peerauthentication-default.yaml`:

```yaml
apiVersion: security.istio.io/v1
kind: PeerAuthentication
metadata:
  name: default
  namespace: starfleet
spec:
  mtls:
    mode: STRICT
```

Apply it:

```sh
kubectl apply -f peerauthentication-default.yaml
```

istiod pushes the change to the sidecars in a few seconds. No pod restarts.

## Prove it with two requests

One request comes from a pod with a sidecar, the other from a pod without one:

```sh
kubectl -n starfleet exec shuttle -c client -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
kubectl -n outpost exec drifter -c client -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

The first prints `200`. The second prints `000`, and `kubectl` reports that the command ended with exit code 56. The sidecar of `probe` expected a TLS handshake, got plain HTTP and reset the connection. There is no HTTP status, because the request never reached the HTTP layer. Keep this apart from a `403`, which comes from an authorization rule after a successful connection.

## Port-level exceptions

`portLevelMtls` sets a different mode for single ports. It is useful when a tool outside the mesh, such as a metrics collector, must reach one port in plain text. It only works in a workload policy, so the policy needs a `selector`. The key is the port the container listens on, not the Service port.

Save this as `peerauthentication-probe-metrics.yaml`:

```yaml
apiVersion: security.istio.io/v1
kind: PeerAuthentication
metadata:
  name: probe-metrics
  namespace: starfleet
spec:
  selector:
    matchLabels:
      app: probe
  mtls:
    mode: STRICT
  portLevelMtls:
    9797:
      mode: PERMISSIVE
```

The workload stays `STRICT` on every port except 9797. The playground `probe` does not serve a port 9797, so you only read this example here; the lab after this page runs it. Each permissive port is an exception to your rule, so keep the list short.

## The client side: DestinationRule TLS modes

A PeerAuthentication decides what the server accepts. What the client sends is decided by the client sidecar. With auto mTLS, Istio picks mutual TLS when the destination has a sidecar, and plain text when it has none. A DestinationRule can override that choice with `trafficPolicy.tls.mode`:

- `DISABLE`: send plain text.
- `SIMPLE`: open a TLS connection that checks only the server.
- `MUTUAL`: open mutual TLS with certificates that you provide yourself.
- `ISTIO_MUTUAL`: open mutual TLS with the certificates that istiod issued. This is the mode for traffic inside the mesh.

A DestinationRule with `DISABLE` towards a `STRICT` server always fails: the client sends plain text and the server resets it. The client sidecar reports the failure to the application as HTTP 503. Try it in the playground. Save this as `destinationrule-probe.yaml`:

```yaml
apiVersion: networking.istio.io/v1
kind: DestinationRule
metadata:
  name: probe
  namespace: starfleet
spec:
  host: probe.starfleet.svc.cluster.local
  trafficPolicy:
    tls:
      mode: DISABLE
```

Apply it and send a request from `shuttle`:

```sh
kubectl apply -f destinationrule-probe.yaml
kubectl -n starfleet exec shuttle -c client -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

It prints `503`. Change `DISABLE` to `ISTIO_MUTUAL` in the file and apply it again. The same request prints `200`. Deleting the DestinationRule also works, because auto mTLS then picks mutual TLS again.

## Rolling out strict mode safely

Work in this order:

1. Give every client that calls the namespace a sidecar. A client without one fails after the change.
2. Look for DestinationRules that set `DISABLE` or `SIMPLE` for hosts in the namespace.
3. Apply the strict policy to one namespace and test with two requests.
4. Widen the scope when the first namespace works.

## Common pitfalls

> [!WARNING]
> - **Writing `portLevelMtls` without a `selector`.** Istio applies port-level settings only to a workload policy.
> - **Creating the policy in the wrong namespace.** A `default` policy in `istio-system` changes the whole mesh.
> - **Reading `000` as a mesh fault.** It is the plain client being reset, which is what strict mode is for.
> - **Mixing up server and client settings.** A PeerAuthentication controls what a sidecar accepts. A DestinationRule controls what a sidecar sends.
