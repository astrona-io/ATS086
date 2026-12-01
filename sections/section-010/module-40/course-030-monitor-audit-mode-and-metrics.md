---
draft: true
exam_objectives:
- Securing Traffic with Network Policies
---
# Monitor, Audit Mode And Metrics

A new default deny policy can cut off traffic that nobody listed. The safe way to roll it out is to see what it would block before it blocks anything. Cilium offers an audit mode for that purpose, a monitor for packet-level events and counters for alerts. This part shows all three.

## The monitor

The command `cilium-dbg monitor` prints events from the datapath of one node, as they happen. The option `--type drop` shows packet drops, and `--type policy-verdict` shows each policy decision.

<!-- astrona:playground:renew -->

Open a terminal and run the monitor on the agent of the node where `probe` runs. Replace `<AGENT>` with the agent pod name.

```sh
kubectl -n kube-system exec <AGENT> -c cilium-agent -- cilium-dbg monitor --type drop
```

In another terminal, apply a default deny policy and send a request from `shuttle`. The monitor prints a drop event with the source and destination, and the drop reason. Press Control and C to stop it. The monitor is lower level than Hubble: it shows identities and packets, and it works with only the agent.

## Audit mode

In audit mode, an endpoint evaluates policy but allows the traffic that the policy would drop. Hubble records those flows with the verdict `AUDIT`. This lets you apply a policy, read what it would block and fix it before you enforce.

Audit mode is set per endpoint. First read the endpoint number of the `probe` pod from the endpoint list on its node, then enable the mode.

```sh
kubectl -n kube-system exec <AGENT> -c cilium-agent -- cilium-dbg endpoint list
kubectl -n kube-system exec <AGENT> -c cilium-agent -- cilium-dbg endpoint config <ENDPOINT-ID> PolicyAuditMode=Enabled
```

With audit mode on and the default deny applied, the request from `shuttle` returns `200` again. The flow list shows it.

```sh
kubectl -n kube-system exec <AGENT> -c cilium-agent -- hubble observe --namespace starfleet --verdict AUDIT --last 10
```

Each line is a request that the policy would have dropped. When the audit shows no flow that you want to keep, turn the mode off so the policy is enforced.

```sh
kubectl -n kube-system exec <AGENT> -c cilium-agent -- cilium-dbg endpoint config <ENDPOINT-ID> PolicyAuditMode=Disabled
```

The setting belongs to the endpoint, so it is lost when the pod is recreated. This makes audit mode a short-lived check and not a permanent setting.

## Metrics

The agent exposes Prometheus metrics when metrics are enabled in the Helm values. The counter `cilium_drop_count_total` counts dropped packets by reason, and the reason `Policy denied` counts policy drops. A rise in this counter after a change is a signal that a policy blocks traffic. A graph or an alert on this counter shows a problem before users report it.

## What you know now

The monitor shows datapath events on one node. Audit mode allows traffic but records what a policy would drop, with the verdict `AUDIT`, and it is set per endpoint. The counter `cilium_drop_count_total` with the reason `Policy denied` supports alerts.

## Common pitfalls

> [!WARNING]
> - **Leaving audit mode on.** The policy then protects nothing.
> - **Expecting audit mode to survive a pod restart.** The setting belongs to the endpoint.
> - **Running the monitor on the wrong node.** It shows only events from its own node.
