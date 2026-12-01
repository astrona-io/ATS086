# Encrypt And Harden Cluster Traffic — Solution

You solve this lab with one Helm upgrade and a restart of the agents. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: look at the starting state

```sh
kubectl get nodes
kubectl -n starfleet-086-020-cap get pods -o wide
helm -n kube-system get values cilium
kubectl -n kube-system exec ds/cilium -c cilium-agent -- cilium-dbg encrypt status
```

The agents report `Disabled`, and the pods run on different nodes.

## Step 2: write the values (checks `wireguard-agents`, `strict-ingress` and `strict-egress`)

All three settings go in one values file. Strict ingress mode needs WireGuard. Do not add `nodeEncryption`: it is deprecated upstream, and in Cilium 1.21.0-pre.4 it makes the agents crash. The cluster uses tunnel mode, so strict mode needs `allowRemoteNodeIdentities: true`.

Save this as `values-cilium.yaml`:

```yaml
encryption:
  enabled: true
  type: wireguard
  strictMode:
    ingress:
      enabled: true
    egress:
      enabled: true
      cidr: 10.244.0.0/16
      allowRemoteNodeIdentities: true
```

Upgrade the release and keep the other values:

```sh
helm repo add cilium https://helm.cilium.io
helm upgrade cilium cilium/cilium --version 1.21.0-pre.4 --namespace kube-system --reuse-values --values values-cilium.yaml --wait --timeout 300s
kubectl -n kube-system get configmap cilium-config -o yaml | grep -E 'enable-wireguard|strict'
```

## Step 3: restart the agents (checks `wireguard-agents`, `strict-ingress` and `strict-egress`)

```sh
kubectl -n kube-system rollout restart daemonset/cilium
kubectl -n kube-system rollout status daemonset/cilium --timeout=300s
```

Check what every agent loaded and reports:

```sh
for pod in $(kubectl -n kube-system get pods -l k8s-app=cilium -o name); do
  kubectl -n kube-system exec "$pod" -c cilium-agent -- cilium-dbg status | grep Encryption
  kubectl -n kube-system exec "$pod" -c cilium-agent -- cilium-dbg config -r -o json | grep -E 'StrictModeIngress|StrictEgress|StrictModeEgress'
done
kubectl get ciliumnodes -o custom-columns='NAME:.metadata.name,KEY:.metadata.annotations.network\.cilium\.io/wg-pub-key'
```

Each status line names `Wireguard` with one peer. Every agent shows `EnableEncryptionStrictModeIngress` and `EnableEncryptionStrictModeEgress` as `true`. Each `CiliumNode` key matches the public key in the status of its agent.

## Step 4: test the traffic (check `traffic-encrypted`)

```sh
PROBE_NODE=$(kubectl -n starfleet-086-020-cap get pods -l app=probe -o jsonpath='{.items[0].spec.nodeName}')
AGENT=$(kubectl -n kube-system get pods -l k8s-app=cilium --field-selector spec.nodeName="$PROBE_NODE" -o name)
kubectl -n kube-system exec "$AGENT" -c cilium-agent -- cat /sys/class/net/cilium_wg0/statistics/rx_bytes
kubectl -n starfleet-086-020-cap exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-020-cap:9898/healthz
kubectl -n kube-system exec "$AGENT" -c cilium-agent -- cat /sys/class/net/cilium_wg0/statistics/rx_bytes
```

The request prints `200`, and the byte count of `cilium_wg0` rises.

## Step 5: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> Do not use `encryption.strictMode.enabled`. The keys live under `encryption.strictMode.egress`, and the old keys are ignored.
>
> Do not mix up the two strict modes. Egress mode needs a CIDR and works on the sending node; ingress mode has only `enabled` and works on the receiving node.
>
> Do not stop after the Helm upgrade. The agents load every one of these settings only when they start.
