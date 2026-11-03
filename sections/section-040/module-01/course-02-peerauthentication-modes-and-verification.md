---
draft: true
exam_objectives:
- Implementing Pod-level Authentication and Authorization
---
# PeerAuthentication Modes And Verification

PeerAuthentication is the resource that tells a sidecar which connections it accepts from its peers. This part explains the modes, the three scopes and the rule that decides between them. It then shows how to check that the setting works.

## The modes

The field `spec.mtls.mode` has four values:

- `UNSET` inherits the mode from a wider scope. If none is set, the mode is `PERMISSIVE`.
- `PERMISSIVE` accepts mutual TLS and plain traffic.
- `STRICT` accepts only mutual TLS. A plain connection is refused.
- `DISABLE` turns mutual TLS off for incoming connections. Traffic is accepted in plain form only.

A client that has a sidecar does not need a setting. With automatic mutual TLS, the client sidecar looks at the destination: if the destination has a sidecar, it uses mutual TLS, and otherwise it sends plain traffic.

## The scopes

A PeerAuthentication applies at three levels:

- **Mesh-wide.** The resource is named `default` and lives in the root namespace of Istio, `istio-system`. It applies to all workloads in the mesh.
- **Namespace-wide.** The resource has no selector and lives in the namespace that it protects. A name of `default` is the usual convention, and only one such resource may exist per namespace.
- **Workload-specific.** The resource has a `selector` with labels, and it applies to the matching workloads only.

The most specific scope wins: a workload policy overrides a namespace policy, and a namespace policy overrides the mesh policy. A common pattern is strict at the mesh or namespace level, with a permissive exception for one workload during a migration.

## A namespace policy

Save the policy to a file first, then apply it:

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

```sh
kubectl apply -f peer-auth.yaml
```

The policy takes effect for the pods in `starfleet` without a restart, because istiod pushes the new configuration to the sidecars.

## Port-level settings

A policy can set a different mode for one port with `portLevelMtls`. This is useful for a port that a probe or a legacy client must reach in plain form. A port-level setting needs a workload `selector`, and the port is the port of the workload, not of the Service. Use it sparingly: each plain port is an exception to the rule.

## Rolling out strict mode safely

The order of work matters:

1. Make sure that all workloads that should talk to the namespace have sidecars. A client without a sidecar fails after the change.
2. Check the traffic. The sidecar log shows requests, and a request in plain form is a client that has no sidecar yet.
3. Apply the strict policy for one namespace and test.
4. Widen the scope when the first namespace works.

Health probes of the kubelet are plain requests from outside the mesh. Istio rewrites application probes so that the kubelet talks to the agent in the pod, and the rewrite keeps probes working under strict mode.

## Verifying the setting

Two requests prove the behaviour. One comes from a pod with a sidecar and the other from a pod without one:

```sh
kubectl -n starfleet exec shuttle -c client -- curl -s -m 8 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
kubectl -n outpost exec drifter -c client -- curl -s -m 8 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

The first request prints `200`. The second fails because the sidecar of `probe` refuses the plain connection. `curl` reports the failure with the status `000` and a connection error, since there is no HTTP response.

Also read the resource and the log:

```sh
kubectl -n starfleet get peerauthentication
kubectl -n starfleet logs deploy/probe -c istio-proxy --tail=20
```

## Common failures

- **A client outside the mesh fails after the change.** This is the expected result of strict mode. Add a sidecar to the client or use a permissive exception.
- **The mode does not change.** A workload policy with a selector overrides the namespace policy. List all policies with `kubectl get peerauthentication -A`.
- **A client in the mesh fails.** Its pod was created before the namespace was labeled and has no sidecar. Recreate the pod.
- **Two namespace policies.** Only one policy without a selector may exist per namespace. The behaviour with two is undefined.

## What you know now

PeerAuthentication sets the incoming mode: permissive, strict or disabled. A mesh, namespace or workload scope decides where it applies, and the most specific scope wins. Strict mode refuses plain connections, so every client needs a sidecar first. You prove it with one request from a mesh pod and one from a pod outside.

## Common pitfalls

- Applying strict mode before all clients have sidecars.
- Writing the policy in the wrong namespace and so scoping it to nothing.
- Reading `000` as a mesh fault. It is the plain client that was refused.
- Setting a port-level mode without a selector.
