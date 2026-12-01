# Strict Mode

With WireGuard on, a pod packet can still leave a node in plain form, for example while the tunnel to a new node is not ready yet. Strict mode closes that gap. When it is on, Cilium drops pod traffic that should be encrypted but is not. This page explains the options and how to enable them.

## Strict egress mode

Strict egress mode works on traffic that leaves a node. You give it a CIDR (Classless Inter-Domain Routing range), normally the pod range of the cluster. Pod traffic to an address inside that range must leave through the encryption. A packet that would leave in plain form is dropped.

The Helm values are under `encryption.strictMode.egress`:

| Value | Default | Meaning |
| --- | --- | --- |
| `encryption.strictMode.egress.enabled` | `false` | Turns strict egress mode on. |
| `encryption.strictMode.egress.cidr` | `""` | The IPv4 range whose traffic must be encrypted. |
| `encryption.strictMode.egress.allowRemoteNodeIdentities` | `false` | Lets the agent look up the identity of remote nodes. You need it with tunnel routing, and with direct routing when the node range and the pod range overlap. |

The chart writes these ConfigMap keys: `enable-encryption-strict-mode-egress`, `encryption-strict-egress-cidr` and `encryption-strict-egress-allow-remote-node-identities`.

Older guides use `encryption.strictMode.enabled` and `encryption.strictMode.cidr` without `egress`. The Cilium 1.20 chart ignores these keys without any error, so strict mode stays off.

## Strict ingress mode

Strict ingress mode works on traffic that arrives at a node. With `encryption.strictMode.ingress.enabled=true`, Cilium drops unencrypted pod-to-pod traffic that arrives from another node. It needs WireGuard, and the ConfigMap key is `enable-encryption-strict-mode-ingress`.

## Enable strict egress mode

The playground uses tunnel routing, and its pod range is `10.244.0.0/16`. Save the values in `values-strict.yaml`:

```yaml
encryption:
  enabled: true
  type: wireguard
  strictMode:
    egress:
      enabled: true
      cidr: 10.244.0.0/16
      allowRemoteNodeIdentities: true
```

Upgrade, keep the existing values and restart the agents:

```sh
helm upgrade cilium cilium/cilium --version 1.21.0-pre.4 --namespace kube-system --reuse-values -f values-strict.yaml --wait --timeout 300s
kubectl -n kube-system rollout restart daemonset/cilium
kubectl -n kube-system rollout status daemonset/cilium --timeout=300s
```

## Check it

Check the ConfigMap, then the configuration that each agent loaded:

```sh
kubectl -n kube-system get configmap cilium-config -o yaml | grep strict
for pod in $(kubectl -n kube-system get pods -l k8s-app=cilium -o name); do
  kubectl -n kube-system exec "$pod" -c cilium-agent -- cilium-dbg config -r -o json | grep -i strict
done
```

Every agent must show `EnableEncryptionStrictModeEgress` as `true`, `EncryptionStrictEgressCIDR` as `10.244.0.0/16` and `EncryptionStrictEgressAllowRemoteNodeIdentities` as `true`. Then check that the application still works through the tunnel:

```sh
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

The request prints `200`.

## Risks

Strict mode drops traffic when a tunnel is missing. During a rolling restart of the agents, a node can be without its tunnel for a short time, and pod traffic to or from it can fail. Enable strict mode when a short interruption is acceptable, and check that every node has its peers first.

A CIDR that is too wide is also a risk. Traffic to addresses inside the range that Cilium does not encrypt would be dropped. Use the pod range only.

## Common pitfalls

> [!WARNING]
> - **Using `encryption.strictMode.enabled`.** The key is `encryption.strictMode.egress.enabled`. The old key is ignored without an error.
> - **Leaving out `allowRemoteNodeIdentities` in tunnel mode.** Traffic between nodes can then be dropped.
> - **Setting a CIDR wider than the pod range.** Traffic to unrelated addresses is dropped.
> - **Checking only the Helm values.** Check that every running agent loaded strict mode.
