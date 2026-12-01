---
exam_objectives:
- Implementing Pod-level Authentication and Authorization
---
# Playground Guide: Require Strict Mutual TLS

Work in a shell on your own computer. `kubectl`, the Kubernetes command-line tool, normally already points at the playground cluster after the playground starts. A kubeconfig is the file that tells `kubectl` which cluster to use and which credentials to send. To be sure that you work on the playground and not on another cluster, select the playground's kubeconfig and check the context:

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-playground-040-01)"
test "$(kubectl config current-context)" = "kind-astro-ats-086-playground-040-01" || exit 1
```

The `test` line stops the shell when the context belongs to another cluster. Keep this shell open while you work through the pages of the module.

## Look at the starting state

This playground is a `kind` cluster with Istio 1.31.4 in sidecar mode. The `starfleet` namespace runs the `probe` web server and the `shuttle` and `scout` client pods, all with a sidecar. The `outpost` namespace runs the `drifter` client pod without a sidecar. No PeerAuthentication exists, so the mesh default, permissive mode, applies. List the pods and their containers:

```sh
kubectl get pods -A -l 'app in (probe,shuttle,scout,drifter)' -o custom-columns=NS:.metadata.namespace,NAME:.metadata.name,CONTAINERS:.spec.containers[*].name,INIT:.spec.initContainers[*].name
```

The `istio-proxy` sidecar runs as a native sidecar, so it shows in the init container column.

Send one request from each side:

```sh
kubectl -n starfleet exec shuttle -c client -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/
kubectl -n outpost exec drifter -c client -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/
```

Both print `200`. In permissive mode the sidecar of `probe` accepts mutual TLS and plain text.

## Require strict mutual TLS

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

## Check the result

Wait a few seconds, then repeat both requests. `shuttle` still prints `200`. `drifter` prints `000`, because the sidecar of `probe` resets a connection that does not start with a TLS handshake.

## Fix a client that sends plain text

Save this as `destinationrule-probe-disable.yaml`. It tells the sidecar of every client to send plain text to `probe`:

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
kubectl apply -f destinationrule-probe-disable.yaml
kubectl -n starfleet exec shuttle -c client -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/
```

The request now fails with `503`, because the client sidecar sends plain text to a server that requires mutual TLS. Change `DISABLE` to `ISTIO_MUTUAL` in the file, apply it again, and the request prints `200`.

## Clean up

```sh
kubectl -n starfleet delete destinationrule probe
kubectl -n starfleet delete peerauthentication default
```

## Common pitfalls

> [!WARNING]
> - **Testing only from a pod with a sidecar.** Strict mode shows only when a plain client is refused.
> - **A DestinationRule with `DISABLE` toward a strict server.** The meshed client fails with `503`.
> - **Reading `000` as a wrong address.** Against a strict server, it means that the plain connection was reset.
