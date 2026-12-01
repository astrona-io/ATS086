# Repair Mutual TLS And Open A Metrics Port — Solution

You solve this lab with one changed DestinationRule and one new workload PeerAuthentication. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: look at the starting state

```sh
kubectl -n starfleet-086-040-01-02 get peerauthentication,destinationrule
kubectl -n starfleet-086-040-01-02 get destinationrule probe -o yaml
kubectl -n starfleet-086-040-01-02 exec shuttle -c client -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-040-01-02:9898/healthz
```

The DestinationRule sets `tls.mode: DISABLE`. That setting is client-side: it tells the sidecar of `shuttle` to send plain text to `probe`. The sidecar of `probe` requires mutual TLS and resets the connection, and the sidecar of `shuttle` reports that as HTTP 503.

## Step 2: repair the DestinationRule (check `shuttle-reaches-probe`)

The mode `ISTIO_MUTUAL` tells the client sidecar to use the certificates that Istio issued. Save this as `destinationrule-probe.yaml`:

```yaml
apiVersion: networking.istio.io/v1
kind: DestinationRule
metadata:
  name: probe
  namespace: starfleet-086-040-01-02
spec:
  host: probe.starfleet-086-040-01-02.svc.cluster.local
  trafficPolicy:
    tls:
      mode: ISTIO_MUTUAL
```

Apply it and repeat the request:

```sh
kubectl apply -f destinationrule-probe.yaml
kubectl -n starfleet-086-040-01-02 exec shuttle -c client -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-040-01-02:9898/healthz
```

It prints `200`. Deleting the DestinationRule would also work for this request, because Istio picks mutual TLS on its own when no rule says otherwise. The task asks for the explicit mode.

## Step 3: open the metrics port (check `metrics-policy`)

A PeerAuthentication with a `selector` applies to one workload and wins over the namespace policy. `portLevelMtls` changes the mode for single ports. It needs a selector, and the key is the port the container listens on. Save this as `peerauthentication-probe-metrics.yaml`:

```yaml
apiVersion: security.istio.io/v1
kind: PeerAuthentication
metadata:
  name: probe-metrics
  namespace: starfleet-086-040-01-02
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

Apply it:

```sh
kubectl apply -f peerauthentication-probe-metrics.yaml
```

## Step 4: test both ports from drifter (checks `drifter-reads-metrics` and `drifter-refused-on-app-port`)

```sh
kubectl -n outpost-086-040-01-02 exec drifter -c client -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-040-01-02:9797/metrics
kubectl -n outpost-086-040-01-02 exec drifter -c client -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-040-01-02:9898/healthz
```

The first command prints `200`. The second prints `000` and ends with exit code 56, because port 9898 still requires mutual TLS. The policy takes a few seconds to reach the sidecar, so repeat a request that still shows the old result.

## Step 5: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> `portLevelMtls` without a `selector` has no effect. Istio applies it only to a workload policy.
>
> Do not set the namespace policy `default` to `PERMISSIVE` to let `drifter` in. That opens port 9898 as well.
>
> A DestinationRule controls what the client sends. A PeerAuthentication controls what the server accepts. A client rule with `DISABLE` towards a `STRICT` server always fails.
