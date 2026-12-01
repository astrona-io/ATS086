# Enable Node-To-Node Encryption: Solution

Connect to the cluster first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-lab-020-02-01)"
```

## Step 1: Check the starting state

```sh
kubectl -n kube-system get configmap cilium-config -o jsonpath='{.data.encrypt-node}{"\n"}'
```

The value is not `true`.

## Step 2: Upgrade the release

The option `--reuse-values` keeps the values of the installed release, including the WireGuard values. The extra `--set` adds node encryption.

```sh
helm repo add cilium https://helm.cilium.io
helm upgrade cilium cilium/cilium --version 1.20.2 --namespace kube-system --reuse-values --set encryption.nodeEncryption=true --wait --timeout 300s
```

## Step 3: Restart the agents

```sh
kubectl -n kube-system rollout restart daemonset/cilium
kubectl -n kube-system rollout status daemonset/cilium --timeout=300s
```

## Step 4: Check

```sh
kubectl -n kube-system get configmap cilium-config -o jsonpath='{.data.encrypt-node}{"\n"}'
for pod in $(kubectl -n kube-system get pods -l k8s-app=cilium -o name); do
  kubectl -n kube-system exec "$pod" -c cilium-agent -- cilium-dbg status | grep Encryption
done
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

The ConfigMap value must be `true`, the agent lines must name Wireguard and the request must print 200. Submit with `astrona submit -c sections/section-020/module-20/labs/lab-01`, then remove the environment with `astrona destroy ats-086-lab-020-02-01`.

## Common pitfalls

> [!WARNING]
> A `helm upgrade` without `--reuse-values` resets values that you did not repeat, so WireGuard could be turned off again.
