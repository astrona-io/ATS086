# Probes, Exclusions And Non-Mesh Clients

Strict mutual TLS (mTLS) sounds simple: every connection to a workload must present a mesh certificate. In practice three kinds of caller do not have one: the kubelet that runs health probes, clients without a sidecar, and callers on ports that you exclude. This page explains how each case works and how to avoid an outage when you turn on strict mode.

## The kubelet cannot do mTLS

The kubelet is the agent on each node that runs liveness and readiness probes. It sends plain HTTP requests to the pod. In strict mode, the sidecar would reject them, and the pod would never become ready. Istio avoids this by rewriting the probe: the injected sidecar configuration changes the probe so that it points at the sidecar agent, on port 15020, and the agent forwards it to the application. This rewrite is on by default.

See the rewrite on the `probe` pod. The `probe` Deployment has a readiness probe, and the rewritten probe path shows in the pod spec.

```sh
kubectl -n starfleet get pod -l app=probe -o jsonpath='{.items[0].spec.containers[?(@.name=="probe")].readinessProbe.httpGet}{"\n"}'
```

The output shows a path that begins with `/app-health/` and port `15020`, not the path and port from the Deployment. The sidecar keeps the original probe in its environment variable `ISTIO_KUBE_APP_PROBERS`, so the agent knows where to forward it. If the rewrite is turned off, the probe must be allowed in another way, for example with a port-level `PERMISSIVE` setting for the probe port.

## Clients without a sidecar

A pod in a namespace without injection, or a pod outside the mesh, has no mesh certificate. In permissive mode the sidecar accepts its plain-text connections. In strict mode it rejects them. In the playground the pod `drifter` in `outpost` has no sidecar. After strict mode is on, a request from `drifter` to `probe` fails with a connection reset, because the sidecar closes a plain-text connection.

Before you enable strict mode, list the callers. A metrics scraper, an ingress controller or a job in another namespace may be outside the mesh. Add them to the mesh, or keep a port-level `PERMISSIVE` exception for the port they use.

## Excluding ports from the sidecar

The sidecar captures traffic with firewall rules. Annotations on the pod can exclude ports from capture: `traffic.sidecar.istio.io/excludeInboundPorts` for traffic that arrives and `traffic.sidecar.istio.io/excludeOutboundPorts` for traffic that leaves. Traffic on an excluded inbound port bypasses the sidecar, so mTLS and AuthorizationPolicy do not apply to it. Use this only for ports that you accept as open, and prefer a port-level `PeerAuthentication` when you want a controlled exception.

## A safe rollout

Move to strict mode in steps. Keep the mesh in permissive mode, which is the default, and enable sidecars in all namespaces that need them. Check which connections still use plain text. Fix or add exceptions for those callers. Then apply a `STRICT` PeerAuthentication for one namespace, test, and widen it.

```sh
kubectl -n outpost exec drifter -c client -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

In permissive mode this prints `200`. With the strict policy from the previous page in place, it prints `000`, which proves that the plain-text caller is now reset.

## What you know now

The kubelet works in strict mode because Istio rewrites probes to go through the sidecar agent. Clients without a sidecar fail in strict mode, so find them first. Port exclusions bypass the sidecar and its policies. A rollout from permissive to strict, one namespace at a time, avoids surprises.

## Common pitfalls

> [!WARNING]
> - **Turning on strict mode before listing the plain-text callers.** Scrapers and jobs fail at once.
> - **Excluding a port to fix a failing connection.** The traffic on that port now has no mTLS and no authorization.
> - **Disabling the probe rewrite without a replacement.** The pod does not become ready in strict mode.
