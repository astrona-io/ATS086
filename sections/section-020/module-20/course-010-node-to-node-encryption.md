# Node-To-Node Encryption With WireGuard

Pod encryption protects the traffic between two Cilium-managed pods. A cluster also has traffic that has a node at one end: the kubelet that runs a health probe, a monitoring agent on the host network that scrapes a pod on another node, two nodes that talk to each other. This page explains the option that covers this traffic, how it works, why the control-plane node opts out and what its limits are.

## The gap that pod encryption leaves

By default, WireGuard in Cilium encrypts only traffic between Cilium-managed pods. These flows stay plain:

- traffic from one node to another node;
- traffic from a pod to a remote node;
- traffic from a node to a remote pod;
- traffic of pods with `hostNetwork: true`, because they use the node address.

Anyone who can capture packets between the nodes can read all of this.

![Which flows WireGuard encrypts with and without node encryption](images/node-encryption-scope.svg)

## The option

Node-to-node encryption is an addition to WireGuard. It does nothing on its own, and it has no effect with IPsec. The Helm value is `encryption.nodeEncryption`, and its default is `false`. Save the change to a file called `values-node-encryption.yaml`:

```yaml
encryption:
  enabled: true
  type: wireguard
  nodeEncryption: true
```

Upgrade the release, keeping the values that are already set, and restart the agents:

```sh
helm upgrade cilium cilium/cilium --version 1.21.0-pre.4 --namespace kube-system --reuse-values -f values-node-encryption.yaml
kubectl -n kube-system rollout restart daemonset/cilium
kubectl -n kube-system rollout status daemonset/cilium --timeout=300s
```

The chart writes `encrypt-node: "true"` to the ConfigMap `cilium-config`. The Cilium documentation marks node-to-node encryption as beta.

## How it works

The interface `cilium_wg0` and the peers stay the same. What changes is the list of allowed IPs. Without node encryption, the allowed IPs of a peer hold the pod addresses of the remote node. With node encryption, they also hold the node address. Packets to or from a remote node address then pass through `cilium_wg0` as well.

## The control-plane opt-out

Cilium turns node-to-node encryption off for traffic to and from Kubernetes control-plane nodes. A node with the label `node-role.kubernetes.io/control-plane` opts out.

The reason is the start-up order. The agents get the WireGuard keys from the API server, and the API server runs on a control-plane node. If traffic to the control plane needed the tunnel first, the tunnel could never be built. The opt-out breaks this loop.

The ConfigMap option `node-encryption-opt-out-labels` holds the label selector for this opt-out. Its default is `node-role.kubernetes.io/control-plane`. List the nodes with that label:

```sh
kubectl get nodes -L node-role.kubernetes.io/control-plane
```

Pod traffic to and from a control-plane node is still encrypted. Only its node traffic stays plain.

## Check the result on every agent

The ConfigMap shows the setting:

```sh
kubectl -n kube-system get configmap cilium-config -o jsonpath='{.data.encrypt-node}{"\n"}'
```

It prints `true`. The `Encryption:` line of `cilium-dbg status` shows what each agent does. With node encryption on, it holds a `NodeEncryption:` field:

```sh
for pod in $(kubectl -n kube-system get pods -l k8s-app=cilium -o name); do
  kubectl -n kube-system get "$pod" -o jsonpath='{.spec.nodeName}{"\n"}'
  kubectl -n kube-system exec "$pod" -c cilium-agent -- cilium-dbg status | grep Encryption
done
```

The field has one of three values:

- `Enabled` means that this agent encrypts node traffic.
- `OptedOut` means that this node carries an opt-out label, so its node traffic stays plain.
- `Disabled` means that this agent runs without node encryption. If the ConfigMap says `true`, the agent has not restarted yet.

In a two-node kind cluster, the worker reports `Enabled` and the control-plane node reports `OptedOut`.

The agent can also print the configuration it loaded when it started. `cilium-dbg config -r -o json` prints it as JSON, and the field `EncryptNode` is `true` once the agent runs with node encryption:

```sh
kubectl -n kube-system exec ds/cilium -c cilium-agent -- cilium-dbg config -r -o json | grep EncryptNode
```

## Documented limits

The Cilium documentation lists traffic that node encryption does not cover:

- North-south load balancer traffic is not encrypted when an intermediate node redirects a request with XDP (eXpress Data Path) acceleration for LoadBalancer and NodePort Services.
- The same applies to direct server return (DSR) when it does not use Geneve dispatch.
- Egress gateway replies are not encrypted when XDP acceleration is on.
- Requests between an external client and a node are not encrypted.

These limits change between releases, so read them for the version you run.

## Common pitfalls

> [!WARNING]
> - **Setting `encryption.nodeEncryption=true` with IPsec.** The option works only with WireGuard.
> - **Expecting node traffic of the control-plane node to be encrypted.** It opts out by default.
> - **Forgetting the agent restart.** The status line then shows `NodeEncryption: Disabled` although the ConfigMap says `true`.
> - **Trusting node encryption with XDP acceleration or DSR.** Redirected load balancer traffic bypasses the tunnel.
