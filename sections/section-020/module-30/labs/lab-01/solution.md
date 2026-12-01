# Enable WireGuard Strict Mode: Solution

Connect to the cluster first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-lab-020-03-01)"
```

## Step 1: Read the starting state

```sh
kubectl -n kube-system exec ds/cilium -c cilium-agent -- cilium-dbg status | grep Encryption
helm -n kube-system get values cilium
```

The status shows that encryption is off, and the Helm values show the settings that you must keep.

## Step 2: Upgrade the release

The option `--reuse-values` keeps the existing values. The three `strictMode` keys set the mode, the range and the exception for remote node identities.

```sh
helm repo add cilium https://helm.cilium.io
helm upgrade cilium cilium/cilium --version 1.20.2 --namespace kube-system --reuse-values --set encryption.enabled=true --set encryption.type=wireguard --set encryption.strictMode.enabled=true --set encryption.strictMode.cidr=10.244.0.0/16 --set encryption.strictMode.allowRemoteNodeIdentities=true --wait --timeout 300s
```

## Step 3: Restart the agents

The agents read their configuration at start.

```sh
kubectl -n kube-system rollout restart daemonset/cilium
kubectl -n kube-system rollout status daemonset/cilium --timeout=300s
```

## Step 4: Check the result

```sh
kubectl -n kube-system exec ds/cilium -c cilium-agent -- cilium-dbg status | grep Encryption
helm -n kube-system get values cilium
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

The status line names Wireguard, the values show the strict mode keys and the request prints 200.

Submit with `astrona submit -c sections/section-020/module-30/labs/lab-01`, then remove the environment with `astrona destroy ats-086-lab-020-03-01`.

## Common pitfalls

> [!WARNING]
> If the request fails after the change, a node may not have its peers yet. Wait for the rollout, check the peer count in the encryption status line and repeat the request.
