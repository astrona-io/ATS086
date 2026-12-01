---
exam_objectives:
- Implementing Pod-level Authentication and Authorization
---
# Playground Guide: Allow One Workload Identity

Work in a shell on your own computer. `kubectl`, the Kubernetes command-line tool, normally already points at the playground cluster after the playground starts. A kubeconfig is the file that tells `kubectl` which cluster to use and which credentials to send. To be sure that you work on the playground and not on another cluster, select the playground's kubeconfig and check the context:

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-playground-040-02)"
test "$(kubectl config current-context)" = "kind-astro-ats-086-playground-040-02" || exit 1
```

The `test` line stops the shell when the context belongs to another cluster. Keep this shell open while you work through the pages of the module.

## Look at the starting state

This playground is a `kind` cluster with Istio 1.31.4 in sidecar mode. The `starfleet` namespace already requires strict mutual TLS. It runs the `probe` web server and the `shuttle` and `scout` client pods, all with a sidecar. List the pods with their service accounts and the policies:

```sh
kubectl -n starfleet get pods -o custom-columns=NAME:.metadata.name,SA:.spec.serviceAccountName
kubectl -n starfleet get peerauthentication,authorizationpolicy
```

No AuthorizationPolicy exists, so both clients reach `probe`:

```sh
kubectl -n starfleet exec shuttle -c client -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/
kubectl -n starfleet exec scout -c client -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/
```

## Allow one identity

Save this as `authorizationpolicy-probe-allow-shuttle.yaml`:

```yaml
apiVersion: security.istio.io/v1
kind: AuthorizationPolicy
metadata:
  name: probe-allow-shuttle
  namespace: starfleet
spec:
  selector:
    matchLabels:
      app: probe
  action: ALLOW
  rules:
  - from:
    - source:
        principals:
        - cluster.local/ns/starfleet/sa/shuttle
```

Apply it:

```sh
kubectl apply -f authorizationpolicy-probe-allow-shuttle.yaml
```

## Check the result

Wait a few seconds and repeat both requests. `shuttle` prints `200`, and `scout` prints `403`. Read the access log of the `probe` sidecar to see the denied request:

```sh
kubectl -n starfleet logs deploy/probe -c istio-proxy --tail=5
```

## Deny writes for everyone

Save this as `authorizationpolicy-probe-deny-delete.yaml`:

```yaml
apiVersion: security.istio.io/v1
kind: AuthorizationPolicy
metadata:
  name: probe-deny-delete
  namespace: starfleet
spec:
  selector:
    matchLabels:
      app: probe
  action: DENY
  rules:
  - to:
    - operation:
        methods:
        - DELETE
```

Apply it and send a `DELETE` from `shuttle`:

```sh
kubectl apply -f authorizationpolicy-probe-deny-delete.yaml
kubectl -n starfleet exec shuttle -c client -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' -X DELETE http://probe.starfleet:9898/
```

It prints `403`. The DENY policy is checked before the ALLOW policy, so it wins even for `shuttle`.

## Clean up

```sh
kubectl -n starfleet delete authorizationpolicy --all
```

## Common pitfalls

> [!WARNING]
> - **Writing `spiffe://` in front of a principal.** The policy field drops the prefix.
> - **Testing only the denied caller.** Confirm that the allowed caller still gets `200`.
> - **Using `spec: {}` to mean allow all.** A policy with no rules denies everything.
