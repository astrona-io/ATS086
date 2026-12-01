# Enable WireGuard Pod Traffic Encryption: Solution

Connect to the cluster first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-lab-020-01-01)"
```

## Step 1: Check the starting state

```sh
kubectl -n starfleet get pods -o wide
kubectl -n kube-system exec ds/cilium -- cilium-dbg status | grep Encryption
```

The pods run on two different nodes. The encryption line shows that encryption is off.

## Step 2: Upgrade the release

The option `--reuse-values` keeps the values of the installed release. The two `--set` options enable encryption and select WireGuard.

```sh
helm repo add cilium https://helm.cilium.io
helm upgrade cilium cilium/cilium --version 1.20.2 --namespace kube-system --reuse-values --set encryption.enabled=true --set encryption.type=wireguard --wait --timeout 300s
```

## Step 3: Restart the agents

The agents read the ConfigMap at start. Restart the DaemonSet and wait until it is ready.

```sh
kubectl -n kube-system rollout restart daemonset/cilium
kubectl -n kube-system rollout status daemonset/cilium --timeout=300s
```

## Step 4: Check every agent

```sh
kubectl -n kube-system get configmap cilium-config -o jsonpath='{.data.enable-wireguard}{"\n"}'
for pod in $(kubectl -n kube-system get pods -l k8s-app=cilium -o name); do
  kubectl -n kube-system exec "$pod" -c cilium-agent -- cilium-dbg status | grep Encryption
done
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

The ConfigMap value must be `true`, every line must start with `Encryption: Wireguard`, and the request must print 200. Submit with `astrona submit -c sections/section-020/module-10/labs/lab-01`, then remove the environment with `astrona destroy ats-086-lab-020-01-01`.

## Common pitfalls

> [!WARNING]
> If an agent reports an error at start, the kernel of the machine that runs the container engine may not support WireGuard. Check the agent log with `kubectl -n kube-system logs <pod>`.
