# Add Node-To-Node Encryption To WireGuard — Solution

You solve this lab with one Helm upgrade, a restart of the agents and one ConfigMap. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: look at the starting state

Check the nodes, the release and the status line of an agent:

```sh
kubectl get nodes
helm -n kube-system get values cilium
kubectl -n kube-system exec ds/cilium -c cilium-agent -- cilium-dbg status | grep Encryption
```

The release sets WireGuard. The status line names `Wireguard` and shows `NodeEncryption: Disabled`.

## Step 2: enable node encryption in the release (check `node-encryption-config`)

`encryption.nodeEncryption` works only with WireGuard. The chart writes it to `cilium-config` as `encrypt-node`. `--reuse-values` keeps `encryption.enabled` and `encryption.type`, so the values file needs only the new key.

Save this as `values-cilium.yaml`:

```yaml
encryption:
  nodeEncryption: true
```

Upgrade the release:

```sh
helm repo add cilium https://helm.cilium.io
helm upgrade cilium cilium/cilium --version 1.21.0-pre.4 --namespace kube-system --reuse-values --values values-cilium.yaml --wait --timeout 300s
```

Then check the ConfigMap:

```sh
kubectl -n kube-system get configmap cilium-config -o yaml | grep -E 'encrypt-node|enable-wireguard'
```

Both keys show `"true"`.

## Step 3: restart the agents (check `agents-node-encryption`)

The agents read `encrypt-node` only at start:

```sh
kubectl -n kube-system rollout restart daemonset/cilium
kubectl -n kube-system rollout status daemonset/cilium --timeout=300s
```

Read the status line on every node:

```sh
for pod in $(kubectl -n kube-system get pods -l k8s-app=cilium -o name); do
  kubectl -n kube-system get "$pod" -o jsonpath='{.spec.nodeName}{"\n"}'
  kubectl -n kube-system exec "$pod" -c cilium-agent -- cilium-dbg status | grep Encryption
done
```

The worker shows `NodeEncryption: Enabled`. The control-plane node shows `NodeEncryption: OptedOut`, because Cilium opts out every node with the label `node-role.kubernetes.io/control-plane`.

## Step 4: record the opted-out node (check `opted-out-node`)

Get the name of the node that opted out:

```sh
kubectl get nodes -l node-role.kubernetes.io/control-plane -o jsonpath='{.items[0].metadata.name}{"\n"}'
```

Save this as `configmap-node-encryption-report.yaml`, with `<CONTROL_PLANE_NODE>` replaced by that name:

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: node-encryption-report
  namespace: starfleet-086-020-02-01
data:
  opted-out: <CONTROL_PLANE_NODE>
```

Apply it:

```sh
kubectl apply -f configmap-node-encryption-report.yaml
```

## Step 5: test pod traffic (check `pod-encryption-kept`)

Node encryption adds to pod encryption; it does not replace it. Each agent still has one peer:

```sh
kubectl -n kube-system exec ds/cilium -c cilium-agent -- cilium-dbg encrypt status
kubectl -n starfleet-086-020-02-01 exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-020-02-01:9898/healthz
```

The status shows `Number of peers: 1`, and the request prints `200`.

## Step 6: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> Do not upgrade without `--reuse-values`. The values file holds only `nodeEncryption`, so without it the release loses WireGuard.
>
> Do not expect `Enabled` on the control-plane node. It opts out on purpose, and removing its label to force encryption is not part of the task.
>
> Do not record the worker in `opted-out`. The key names the node whose agent reports `OptedOut`.
