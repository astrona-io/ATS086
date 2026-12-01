# Require Strict Mutual TLS — Solution

You solve this lab with one PeerAuthentication and one recreated pod. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: look at the starting state

List the pods and their containers. Istio 1.30 adds the proxy as a native sidecar, which is an init container that keeps running, so look at both lists:

```sh
kubectl -n starfleet-086-040-01-01 get pods -o custom-columns=NAME:.metadata.name,CONTAINERS:.spec.containers[*].name,INIT:.spec.initContainers[*].name
kubectl -n starfleet-086-040-01-01 get peerauthentication
```

`probe` and `shuttle` show `istio-proxy`. `scout` shows only `client`. No PeerAuthentication exists yet.

Send a request from `drifter`, which has no sidecar:

```sh
kubectl -n outpost-086-040-01-01 exec drifter -c client -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-040-01-01:9898/healthz
```

It prints `200`, because the default mode is permissive.

## Step 2: require strict mutual TLS (check `peerauthentication-strict`)

A PeerAuthentication without a `selector` covers every workload in its namespace. The mode `STRICT` makes each sidecar accept only mutual TLS connections.

Save this as `peerauthentication-default.yaml`:

```yaml
apiVersion: security.istio.io/v1
kind: PeerAuthentication
metadata:
  name: default
  namespace: starfleet-086-040-01-01
spec:
  mtls:
    mode: STRICT
```

Apply it:

```sh
kubectl apply -f peerauthentication-default.yaml
```

## Step 3: check the mesh client (check `shuttle-reaches-probe`)

`shuttle` has a sidecar, so its proxy opens a mutual TLS connection to `probe` without any change:

```sh
kubectl -n starfleet-086-040-01-01 exec shuttle -c client -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-040-01-01:9898/healthz
```

It prints `200`.

## Step 4: recreate scout with a sidecar (check `scout-in-mesh`)

Istio injects the sidecar only when a pod is created. Changing a label on a running pod does nothing, so you replace the pod. Save the pod without the opt-out label as `pod-scout.yaml`:

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: scout
  namespace: starfleet-086-040-01-01
  labels:
    app: scout
spec:
  serviceAccountName: scout
  containers:
  - name: client
    image: curlimages/curl:8.22.0
    command: ["sh", "-c", "while true; do sleep 30; done"]
```

Replace the running pod and wait until the new one is ready:

```sh
kubectl replace --force -f pod-scout.yaml
kubectl -n starfleet-086-040-01-01 wait --for=condition=Ready pod/scout --timeout=180s
kubectl -n starfleet-086-040-01-01 exec scout -c client -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-040-01-01:9898/healthz
```

`kubectl replace --force` deletes the pod and creates it again from the file. The last command prints `200`.

## Step 5: check the plain client (check `drifter-refused`)

```sh
kubectl -n outpost-086-040-01-01 exec drifter -c client -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-040-01-01:9898/healthz
```

It prints `000` and `kubectl` reports that the command ended with exit code 56. The sidecar of `probe` expects a TLS handshake, receives plain HTTP and resets the connection. There is no HTTP status, because the request never reached the HTTP layer.

## Step 6: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> A PeerAuthentication named `default` in `istio-system` changes the whole mesh, not one namespace. Create it in `starfleet-086-040-01-01`.
>
> Removing the label from the running `scout` pod does not add a sidecar. Injection happens only when the API server creates a pod.
>
> An HTTP 503 or 403 is not the same result as a reset. A reset (status `000`) shows that mutual TLS refused the client; a 403 comes from an authorization policy.
