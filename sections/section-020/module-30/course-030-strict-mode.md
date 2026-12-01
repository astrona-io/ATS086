---
draft: true
exam_objectives:
- Implementing Node and Pod Level Encryption
---
# Strict Mode

With WireGuard enabled, a pod packet that cannot be encrypted can still be sent in plain form, for example while a tunnel is not yet established. Strict mode closes that gap. When it is on, Cilium drops pod traffic between nodes that is not encrypted. This part explains the options and how to enable it.

## What strict mode does

In strict mode, the agent applies a rule to traffic that matches a CIDR (Classless Inter-Domain Routing range), which is normally the pod network. Traffic between nodes whose source and destination are both inside that range must be encrypted. A packet that arrives in plain form, or that would leave in plain form, is dropped.

The Helm values are these.

- `encryption.strictMode.enabled` turns the mode on.
- `encryption.strictMode.cidr` is the range of pod addresses that must be encrypted.
- `encryption.strictMode.allowRemoteNodeIdentities` allows plain traffic from remote node identities. It is needed when node-to-node encryption is off.

In the playground the pod range is `10.244.0.0/16`.

## Enabling it

<!-- astrona:playground:renew -->

```sh
helm upgrade cilium cilium/cilium --version 1.20.2 --namespace kube-system --reuse-values --set encryption.enabled=true --set encryption.type=wireguard --set encryption.strictMode.enabled=true --set encryption.strictMode.cidr=10.244.0.0/16 --set encryption.strictMode.allowRemoteNodeIdentities=true --wait --timeout 300s
kubectl -n kube-system rollout restart daemonset/cilium
kubectl -n kube-system rollout status daemonset/cilium --timeout=300s
```

Then check that the application still works and that the values are set.

```sh
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
helm -n kube-system get values cilium
```

The request prints `200`, because the tunnel carries it. The Helm values show the three strict mode keys.

## Risks

Strict mode drops traffic when a tunnel is missing. During a rolling restart of the agents, a node can be without a tunnel for a short time, and pod traffic to or from it can fail during that time. Enable strict mode in a window when a short interruption is acceptable, and check that every node has its peers first.

Setting the CIDR too wide is also a risk. Traffic from the pod range to addresses that are not under Cilium's control, but that fall inside the range, would be dropped. Use the pod range only.

## What you know now

Strict mode drops unencrypted pod traffic between nodes. It needs a CIDR and an extra option when node encryption is off. It protects against a silent fall back to plain text, and it can interrupt traffic during agent restarts.

## Common pitfalls

> [!WARNING]
> - **Setting a CIDR wider than the pod range.** Traffic to unrelated addresses is dropped.
> - **Enabling strict mode before all nodes have peers.** Traffic to a node without a tunnel fails.
> - **Forgetting `allowRemoteNodeIdentities` when node encryption is off.** Traffic that needs it fails.
