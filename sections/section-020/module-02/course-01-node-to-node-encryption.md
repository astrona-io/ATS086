---
draft: true
exam_objectives:
- Implementing Node and Pod Level Encryption
---
# Node-To-Node Encryption With WireGuard

Pod encryption protects the traffic that pods exchange. A cluster also has traffic that does not involve two Cilium-managed pods: a node scraping the metrics of a pod, a pod calling an agent on the host network, a node talking to another node. This part explains the option that covers this traffic, the way it works, why it leaves out the control-plane nodes and what its documented limits are.

## The gap that pod encryption leaves

The documentation states the default scope plainly: WireGuard encryption encrypts traffic between Cilium-managed pods. Three kinds of traffic stay in plain form:

- Traffic from one node to another node.
- Traffic from a pod to a node.
- Traffic from a node to a pod.

Examples are the kubelet that contacts a pod for a health probe, a monitoring agent on a node that scrapes a pod on another node and a pod on the host network that calls a service on a remote node. An attacker who can capture packets between nodes can read all of this.

## The option

Node-to-node encryption is an addition to WireGuard. It cannot be used alone. The Helm values are:

```sh
helm upgrade cilium cilium/cilium --version 1.20.2 --namespace kube-system --reuse-values --set encryption.enabled=true --set encryption.type=wireguard --set encryption.nodeEncryption=true
```

The chart writes `encrypt-node: "true"` to the ConfigMap `cilium-config`. As with all agent options, the agents read it at start and need a restart. The documentation marks the feature as beta, so check the release notes of your version before you rely on it in production.

## How it works

The tunnel interface and the peers are the same as for pod encryption. What changes is the set of allowed IPs. In pod encryption, the allowed IPs of a peer hold the pod addresses of the remote node. With node encryption, the allowed IPs also hold the node address. Packets that the kernel routes to a remote node address, or that come from a pod and go to a remote node, then pass through `cilium_wg0`.

The datapath must also treat the node address as a destination that needs encryption. Cilium keeps the information about which addresses belong to which node in its maps. Packets whose destination is the node address of a remote node are sent into the tunnel.

## The control-plane opt-out

The documentation contains a warning: Cilium automatically disables node-to-node encryption from and to Kubernetes control-plane nodes. Any node that has the label `node-role.kubernetes.io/control-plane` opts out.

The reason is a start-up problem. A node that wants to join the cluster, or an agent that wants to read the `CiliumNode` objects, has to reach the API server on a control-plane node before the WireGuard tunnel to that node exists. If the traffic to the control plane required the tunnel, the tunnel could never be set up, because the keys come from the API server. The opt-out breaks this loop.

The label that triggers the opt-out is a ConfigMap option: `node-encryption-opt-out-labels`. Its default is `node-role.kubernetes.io/control-plane`. You can change the option to opt out other nodes, for example nodes that run a load balancer. In a two-node kind cluster, one node is the control plane, so the node traffic between the two nodes is opted out on the control-plane side.

To see which nodes carry the label, run:

```sh
kubectl get nodes -L node-role.kubernetes.io/control-plane
```

## Documented limits

The documentation lists limits that you must check before you enable the option:

- The feature is beta.
- Node-to-node encryption does not work together with some load balancer acceleration modes, such as XDP (eXpress Data Path) acceleration and direct server return (DSR). Traffic that uses these paths bypasses the tunnel.
- Control-plane nodes are opted out, as described above.

Read the current limits in the documentation of your Cilium version. They change between releases.

## Verifying the change

Check the ConfigMap, the rollout and the status line on every agent:

```sh
kubectl -n kube-system get configmap cilium-config -o jsonpath='{.data.encrypt-node}{"\n"}'
kubectl -n kube-system rollout status daemonset/cilium --timeout=300s
for pod in $(kubectl -n kube-system get pods -l k8s-app=cilium -o name); do
  kubectl -n kube-system exec "$pod" -c cilium-agent -- cilium-dbg status | grep Encryption
done
```

The ConfigMap value is `true`. Every line still starts with `Encryption: Wireguard`. The line of an agent includes the state of node encryption, and a node that is opted out reports it. Read the line for each node and match it with the node labels.

## What you know now

Node-to-node encryption adds the node addresses to the WireGuard allowed IPs, so that traffic between nodes, from pods to nodes and from nodes to pods goes through the tunnel. It is enabled with `encryption.nodeEncryption=true` on top of WireGuard. Control-plane nodes are opted out by default, because the tunnel setup needs the API server. The feature is beta and has limits with some load balancer modes.

## Questions to ask before you enable it

- Which node-level traffic do you need to protect, and is the control plane part of that traffic? The control plane is opted out by default.
- Does the cluster use XDP acceleration or direct server return? These paths are not covered.
- Is beta status acceptable for the environment? Check the release notes of the version that you run.
- Can the nodes handle the extra encryption work? Node traffic now costs processor time as pod traffic does.

## Common pitfalls

- Setting `encryption.nodeEncryption=true` without `encryption.enabled` and `encryption.type=wireguard`.
- Expecting traffic to the control-plane node to be encrypted. It is opted out by default.
- Forgetting the agent restart after the upgrade.
- Using the feature together with XDP acceleration or DSR and assuming all traffic is encrypted.
