# Enable WireGuard Pod Traffic Encryption — Solution

You solve this lab with one Helm upgrade and a restart of the Cilium agents. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: look at the starting state

Check where the pods run and what the agents report now:

```sh
kubectl -n starfleet-086-020-01-01 get pods -o wide
helm -n kube-system get values cilium
kubectl -n kube-system exec ds/cilium -c cilium-agent -- cilium-dbg encrypt status
```

The `NODE` column shows `shuttle` and `probe` on different nodes. The encryption status shows `Disabled`.

## Step 2: enable WireGuard in the Helm release (check `wireguard-config`)

The Helm chart turns `encryption.enabled` and `encryption.type` into the ConfigMap key `enable-wireguard` in `cilium-config`. `--reuse-values` keeps the values the release already has, so the upgrade changes only encryption.

Save this as `values-cilium.yaml`:

```yaml
encryption:
  enabled: true
  type: wireguard
```

Upgrade the release:

```sh
helm repo add cilium https://helm.cilium.io
helm upgrade cilium cilium/cilium --version 1.21.0-pre.4 --namespace kube-system --reuse-values --values values-cilium.yaml --wait --timeout 300s
```

Then check the ConfigMap:

```sh
kubectl -n kube-system get configmap cilium-config -o jsonpath='{.data.enable-wireguard}{"\n"}'
```

It prints `true`.

## Step 3: restart the agents (check `agents-wireguard`)

An agent reads `cilium-config` only when it starts. Restart the DaemonSet and wait for the rollout:

```sh
kubectl -n kube-system rollout restart daemonset/cilium
kubectl -n kube-system rollout status daemonset/cilium --timeout=300s
```

Read the status of every agent:

```sh
for pod in $(kubectl -n kube-system get pods -l k8s-app=cilium -o name); do
  kubectl -n kube-system exec "$pod" -c cilium-agent -- cilium-dbg encrypt status
done
```

Each agent shows `Encryption: Wireguard`, the interface `cilium_wg0` and one peer, the other node.

## Step 4: compare the public keys (check `public-keys`)

Each agent creates its own key pair and publishes the public key on its `CiliumNode`. The other agent reads it from there to set up its peer:

```sh
kubectl get ciliumnodes -o custom-columns='NAME:.metadata.name,KEY:.metadata.annotations.network\.cilium\.io/wg-pub-key'
```

Each key matches the `Public key:` line of the agent on the same node.

## Step 5: test the encrypted path (check `cross-node-encrypted`)

Find the `probe` node and read the received bytes of `cilium_wg0` in its agent, which runs in the host network of the node:

```sh
PROBE_NODE=$(kubectl -n starfleet-086-020-01-01 get pods -l app=probe -o jsonpath='{.items[0].spec.nodeName}')
AGENT=$(kubectl -n kube-system get pods -l k8s-app=cilium --field-selector spec.nodeName="$PROBE_NODE" -o name)
kubectl -n kube-system exec "$AGENT" -c cilium-agent -- cat /sys/class/net/cilium_wg0/statistics/rx_bytes
kubectl -n starfleet-086-020-01-01 exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-020-01-01:9898/healthz
kubectl -n kube-system exec "$AGENT" -c cilium-agent -- cat /sys/class/net/cilium_wg0/statistics/rx_bytes
```

The request prints `200`, and the second byte count is higher than the first.

## Step 6: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> Do not leave out `--reuse-values`. Without it, Helm resets every other value of the release to the chart default.
>
> Do not stop after the Helm upgrade. The ConfigMap changes at once, but the running agents keep the old setting until they restart.
>
> Do not copy public keys by hand. The agents create and publish them.
