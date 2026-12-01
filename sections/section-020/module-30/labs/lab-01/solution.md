# Enforce Strict Egress Encryption — Solution

You solve this lab with one Helm upgrade that turns on WireGuard and strict egress mode together, then a restart of the agents. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: look at the starting state

```sh
kubectl -n starfleet-086-020-03-01 get pods -o wide
helm -n kube-system get values cilium
kubectl -n kube-system exec ds/cilium -c cilium-agent -- cilium-dbg encrypt status
```

The pod addresses are in `10.244.0.0/16`, and the agents report `Disabled`.

## Step 2: write the values (checks `wireguard-agents` and `strict-egress-config`)

Strict egress mode needs WireGuard. Its keys live under `encryption.strictMode.egress`. `cidr` is the pod range whose traffic must be encrypted. The cluster uses tunnel mode, so `allowRemoteNodeIdentities` must be `true`.

Save this as `values-cilium.yaml`:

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

Upgrade the release and keep the other values:

```sh
helm repo add cilium https://helm.cilium.io
helm upgrade cilium cilium/cilium --version 1.21.0-pre.4 --namespace kube-system --reuse-values --values values-cilium.yaml --wait --timeout 300s
kubectl -n kube-system get configmap cilium-config -o yaml | grep -E 'enable-wireguard|strict'
```

The ConfigMap shows `enable-wireguard: "true"`, `enable-encryption-strict-mode-egress: "true"`, `encryption-strict-egress-cidr: 10.244.0.0/16` and `encryption-strict-egress-allow-remote-node-identities: "true"`.

## Step 3: restart the agents (checks `wireguard-agents` and `agents-strict`)

```sh
kubectl -n kube-system rollout restart daemonset/cilium
kubectl -n kube-system rollout status daemonset/cilium --timeout=300s
```

Check what every agent loaded:

```sh
for pod in $(kubectl -n kube-system get pods -l k8s-app=cilium -o name); do
  kubectl -n kube-system exec "$pod" -c cilium-agent -- cilium-dbg encrypt status
  kubectl -n kube-system exec "$pod" -c cilium-agent -- cilium-dbg config -r -o json | grep -i strict
done
```

Each agent shows `Encryption: Wireguard` with one peer, `EnableEncryptionStrictModeEgress` as `true`, `EncryptionStrictEgressCIDR` as `10.244.0.0/16` and `EncryptionStrictEgressAllowRemoteNodeIdentities` as `true`.

## Step 4: test the traffic (check `traffic-kept`)

```sh
kubectl -n starfleet-086-020-03-01 exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-020-03-01:9898/healthz
```

The request prints `200`. It reaches `probe` through the WireGuard tunnel; a plain packet to the pod range would now be dropped.

## Step 5: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> Do not use `encryption.strictMode.enabled` or `encryption.strictMode.cidr`. The Cilium 1.20 chart ignores these keys, and strict mode stays off.
>
> Do not leave out `allowRemoteNodeIdentities` in tunnel mode. Traffic between the nodes can then be dropped.
>
> Do not set a CIDR wider than the pod range, and do not stop before the restart: the agents load strict mode only when they start.
