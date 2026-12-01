# Require Strict Mutual TLS: Solution

Connect to the cluster first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-lab-040-01-01)"
```

## Step 1: Check the starting state

```sh
kubectl -n starfleet get pods -o jsonpath='{range .items[*]}{.metadata.name}{": "}{.spec.containers[*].name}{"\n"}{end}'
kubectl -n outpost exec drifter -c client -- curl -s -m 8 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

The pods in `starfleet` have a sidecar, and `drifter` reaches `probe` in the default mode.

## Step 2: Write the policy

A policy without a `selector` applies to the whole namespace. Save this as `peer-auth.yaml`:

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
kubectl apply -f peer-auth.yaml
```

## Step 3: Check both clients

```sh
kubectl -n starfleet exec shuttle -c client -- curl -s -m 8 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
kubectl -n outpost exec drifter -c client -- curl -s -m 8 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

The first request prints 200. The second prints 000, because the connection is refused. Submit with `astrona submit -c sections/section-040/module-10/labs/lab-01`, then remove the environment with `astrona destroy ats-086-lab-040-01-01`.

## Common pitfalls

> [!WARNING]
> A policy in the wrong namespace changes nothing for `starfleet`. A policy in `istio-system` named `default` would change the whole mesh.
