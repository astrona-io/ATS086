# Monitor, Audit Mode And Metrics

A new policy can cut off traffic that nobody listed. The safe way to roll it out is to see what it would block before it blocks anything. Cilium offers an audit mode for this, a monitor for events on one node and counters for alerts. This page shows all three.

Find the agent on the node of `probe` first, as on the earlier pages:

```sh
NODE=$(kubectl -n starfleet get pod -l app=probe -o jsonpath='{.items[0].spec.nodeName}')
AGENT=$(kubectl -n kube-system get pod -l k8s-app=cilium --field-selector spec.nodeName=$NODE -o jsonpath='{.items[0].metadata.name}')
```

## The monitor

The command `cilium-dbg monitor` prints events from the datapath of one node as they happen. `--type drop` shows dropped packets, and `--type policy-verdict` shows each policy decision. Run it in one terminal:

```sh
kubectl -n kube-system exec $AGENT -c cilium-agent -- cilium-dbg monitor --type drop
```

In a second terminal, apply a default deny policy for `starfleet` and send a request from `shuttle`. The monitor prints a drop event with the source and destination identities and the drop reason. Press Control and C to stop it. The monitor works at a lower level than Hubble: it shows identities and packets of one node, and it needs only the agent.

## Audit mode

In audit mode, Cilium still checks every packet against the policies of an endpoint, but it forwards the packets that a policy would drop. Hubble records those flows with the verdict `AUDIT`. You can apply a policy, read what it would block and fix it before it drops anything.

Audit mode can be set for one endpoint or for the whole cluster.

**One endpoint.** The CiliumEndpoint object of the pod holds the endpoint id. Set the option in the agent on the pod's node, then read it back:

```sh
PROBE=$(kubectl -n starfleet get pod -l app=probe -o jsonpath='{.items[0].metadata.name}')
ID=$(kubectl -n starfleet get ciliumendpoint $PROBE -o jsonpath='{.status.id}')
kubectl -n kube-system exec $AGENT -c cilium-agent -- cilium-dbg endpoint config $ID PolicyAuditMode=Enabled
kubectl -n kube-system exec $AGENT -c cilium-agent -- cilium-dbg endpoint get $ID -o jsonpath='{[*].spec.options.PolicyAuditMode}'
```

The last command prints `Enabled`. This setting is lost when the agent restarts or the pod is recreated, so it suits a short test.

**Every endpoint.** Set the key `policy-audit-mode` to `"true"` in the ConfigMap `cilium-config` (the Helm value `policyAuditMode`) and restart the agents. Every endpoint on every node is then in audit mode until you set it back.

With audit mode on the `probe` endpoint, write a policy that admits only `shuttle`. Save it as `ciliumnetworkpolicy-probe-ingress.yaml`:

```yaml
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: probe-ingress
  namespace: starfleet
spec:
  endpointSelector:
    matchLabels:
      app: probe
  ingress:
  - fromEndpoints:
    - matchLabels:
        app: shuttle
    toPorts:
    - ports:
      - port: "9898"
        protocol: TCP
```

Apply it and send a request from `drifter`, which the policy would drop:

```sh
kubectl apply -f ciliumnetworkpolicy-probe-ingress.yaml
kubectl -n outpost exec drifter -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
kubectl -n kube-system exec $AGENT -c cilium-agent -- hubble observe --verdict AUDIT --from-pod outpost/drifter --last 5
```

The request prints `200`, and Hubble lists the flow with the verdict `AUDIT`. Each `AUDIT` flow is a connection that the policy would have dropped. When the list holds only traffic you want to block, switch audit mode off, and the policy starts to drop:

```sh
kubectl -n kube-system exec $AGENT -c cilium-agent -- cilium-dbg endpoint config $ID PolicyAuditMode=Disabled
kubectl delete -f ciliumnetworkpolicy-probe-ingress.yaml
```

## Metrics

The agent exports Prometheus metrics when metrics are switched on in the Helm values (`prometheus.enabled`). The counter `cilium_drop_count_total` counts dropped packets by reason, and the reason `Policy denied` counts policy drops. A rise of this counter after a change is a sign that a policy blocks traffic, and an alert on it shows a problem before users report it.

## What you know now

The monitor shows datapath events of one node. Audit mode forwards what a policy would drop and records it as `AUDIT`. It can be set for one endpoint with `cilium-dbg endpoint config`, which a restart resets, or for every endpoint with `policy-audit-mode` in `cilium-config`. The counter `cilium_drop_count_total` with the reason `Policy denied` supports alerts.

## Common pitfalls

> [!WARNING]
> - **Leaving audit mode on.** The policy then drops nothing.
> - **Expecting the endpoint setting to survive a restart.** A new agent or a new pod starts without it.
> - **Running `cilium-dbg endpoint config` in the agent of another node.** Each agent knows only its own endpoints.
