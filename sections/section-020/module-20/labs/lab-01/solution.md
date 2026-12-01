# Enforce Strict Ingress Encryption — Solution

You solve this lab with one Helm upgrade and a restart of the agents. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: look at the starting state

Check the nodes, the release and the ConfigMap:

```sh
kubectl get nodes
helm -n kube-system get values cilium
kubectl -n kube-system get configmap cilium-config -o yaml | grep -E 'enable-wireguard|strict'
```

The release sets WireGuard. The ConfigMap has `enable-wireguard: "true"` and no strict mode key.

## Step 2: enable strict ingress mode in the release (check `strict-ingress-config`)

`encryption.strictMode.ingress.enabled` works only with WireGuard. The chart writes it to `cilium-config` as `enable-encryption-strict-mode-ingress`. `--reuse-values` keeps `encryption.enabled` and `encryption.type`, so the values file needs only the new key.

Save this as `values-cilium.yaml`:

```yaml
encryption:
  strictMode:
    ingress:
      enabled: true
```

Upgrade the release:

```sh
helm repo add cilium https://helm.cilium.io
helm upgrade cilium cilium/cilium --version 1.21.0-pre.4 --namespace kube-system --reuse-values --values values-cilium.yaml --wait --timeout 300s
```

Then check the ConfigMap:

```sh
kubectl -n kube-system get configmap cilium-config -o yaml | grep -E 'enable-encryption-strict-mode-ingress|enable-wireguard'
```

Both keys show `"true"`.

## Step 3: restart the agents (check `agents-strict-ingress`)

The agents read the ConfigMap only at start:

```sh
kubectl -n kube-system rollout restart daemonset/cilium
kubectl -n kube-system rollout status daemonset/cilium --timeout=300s
```

Read the loaded configuration on every node:

```sh
for pod in $(kubectl -n kube-system get pods -l k8s-app=cilium -o name); do
  kubectl -n kube-system get "$pod" -o jsonpath='{.spec.nodeName}{"\n"}'
  kubectl -n kube-system exec "$pod" -c cilium-agent -- cilium-dbg config -r -o json | grep EnableEncryptionStrictModeIngress
done
```

Every agent shows `"EnableEncryptionStrictModeIngress": true`.

## Step 4: test pod traffic (check `pod-encryption-kept`)

Strict ingress mode drops only plain pod traffic. Traffic through the tunnel still works. Each agent still has one peer:

```sh
kubectl -n kube-system exec ds/cilium -c cilium-agent -- cilium-dbg encrypt status
kubectl -n starfleet-086-020-02-01 exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-020-02-01:9898/healthz
```

The status shows `Number of peers: 1`, and the request prints `200`.

## Step 5: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> Do not upgrade without `--reuse-values`. The values file holds only `strictMode`, so without it the release loses WireGuard.
>
> Do not use `encryption.strictMode.egress` for this task. Egress mode works on the sending node; the task is about traffic that arrives at a node.
>
> Do not enable `encryption.nodeEncryption`. It is deprecated upstream, and in Cilium 1.21.0-pre.4 it makes the agents crash.
