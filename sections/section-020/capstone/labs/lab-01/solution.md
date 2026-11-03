# Encryption Capstone: Solution

Connect to the cluster first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-lab-020-cap)"
```

## Step 1: Check the starting state

```sh
kubectl -n kube-system exec ds/cilium -- cilium-dbg status | grep Encryption
kubectl get ciliumnodes -o custom-columns='NODE:.metadata.name,KEY:.metadata.annotations.network\.cilium\.io/wg-pub-key'
```

Encryption is off and no node has a public key.

## Step 2: Upgrade the release

Node encryption needs WireGuard, so all three values go in one upgrade.

```sh
helm repo add cilium https://helm.cilium.io
helm upgrade cilium cilium/cilium --version 1.20.2 --namespace kube-system --reuse-values --set encryption.enabled=true --set encryption.type=wireguard --set encryption.nodeEncryption=true --wait --timeout 300s
```

## Step 3: Restart the agents

```sh
kubectl -n kube-system rollout restart daemonset/cilium
kubectl -n kube-system rollout status daemonset/cilium --timeout=300s
```

## Step 4: Check

```sh
kubectl -n kube-system get configmap cilium-config -o jsonpath='{.data.enable-wireguard}{" "}{.data.encrypt-node}{"\n"}'
for pod in $(kubectl -n kube-system get pods -l k8s-app=cilium -o name); do
  kubectl -n kube-system exec "$pod" -c cilium-agent -- cilium-dbg status | grep Encryption
done
kubectl get ciliumnodes -o custom-columns='NODE:.metadata.name,KEY:.metadata.annotations.network\.cilium\.io/wg-pub-key'
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

Both ConfigMap values must be `true`, every agent must name Wireguard, every node must show a key and the request must print 200. Submit with `astrona submit -c sections/section-020/capstone/labs/lab-01`, then remove the environment with `astrona destroy ats-086-lab-020-cap`.

## Common pitfalls

> [!WARNING]
> If the nodes show no key, the agent could not create the WireGuard interface. Check the agent log, and the kernel support of the machine that runs the container engine.
