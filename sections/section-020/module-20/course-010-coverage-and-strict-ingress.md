# Encryption Coverage And Strict Ingress

Pod encryption protects the traffic between two Cilium-managed pods on different nodes. A cluster also has traffic with a node at one end: the kubelet that runs a health probe, a monitoring agent on the host network, two nodes that talk to each other. This page shows which of these flows WireGuard covers in Cilium 1.21.0-pre.4, why this course does not use node encryption, and how strict ingress mode drops plain pod traffic that arrives at a node.

## What WireGuard covers

With `encryption.type=wireguard`, Cilium sends a packet through `cilium_wg0` when its destination is a pod on another node. In the default VXLAN tunnel mode, the datapath of Cilium 1.21.0-pre.4 goes one step further: it sends every packet that goes into the tunnel through `cilium_wg0`. Traffic from a node to a pod on another node travels in the tunnel, so it is encrypted as well.

| Flow | VXLAN tunnel mode with WireGuard |
| --- | --- |
| Pod to pod, same node | Plain. The packet never leaves the node. |
| Pod to pod, two nodes | Encrypted. |
| Node or host-network pod to a pod on another node | Encrypted, because the packet travels in the tunnel. |
| Traffic to a node address, for example node to node or host-network pod to host-network pod | Plain. The packet does not use the tunnel. |

The table in the Cilium documentation lists node-to-pod traffic as covered only by node encryption. That describes native routing, where there is no tunnel. Read the table for the routing mode that you run, and prove the result with a capture, as module 30 shows.

![Which flows WireGuard encrypts in VXLAN tunnel mode](images/encryption-scope.svg)

## Why this course does not use node encryption

> [!NOTE]
> Cilium has a Helm value `encryption.nodeEncryption` that adds node addresses to the WireGuard tunnel. Upstream Cilium has deprecated WireGuard node encryption and targets its removal for v1.22. In Cilium 1.21.0-pre.4, enabling it also makes every agent crash with `panic: assignment to entry in nil map`, a bug that is fixed upstream but not in a release yet. This course therefore does not teach it. To protect traffic between node addresses, use an encrypted protocol such as TLS in the application.

## Strict ingress mode

Encryption on the sending node is not enough when a node also accepts plain pod traffic. A misconfigured node, or an attacker on the node network, can send unencrypted packets to a pod. Strict ingress mode closes this gap on the receiving side. When it is on, Cilium drops cluster-internal pod traffic that arrives at the node without passing through the WireGuard tunnel.

The Helm value is `encryption.strictMode.ingress.enabled`, and its default is `false`. It needs WireGuard; it does not work with IPsec. It works in tunnel mode and in native routing mode. Save the change to a file called `values-strict-ingress.yaml`:

```yaml
encryption:
  enabled: true
  type: wireguard
  strictMode:
    ingress:
      enabled: true
```

Upgrade the release, keeping the values that are already set, and restart the agents so that they load the new setting:

```sh
helm upgrade cilium cilium/cilium --version 1.21.0-pre.4 --namespace kube-system --reuse-values -f values-strict-ingress.yaml
kubectl -n kube-system rollout restart daemonset/cilium
kubectl -n kube-system rollout status daemonset/cilium --timeout=300s
```

The chart writes `enable-encryption-strict-mode-ingress: "true"` to the ConfigMap `cilium-config`.

## Check the result on every agent

The ConfigMap shows the setting:

```sh
kubectl -n kube-system get configmap cilium-config -o jsonpath='{.data.enable-encryption-strict-mode-ingress}{"\n"}'
```

It prints `true`. The agent prints the configuration it loaded when it started with `cilium-dbg config -r -o json`. The field `EnableEncryptionStrictModeIngress` is `true` once the agent runs with strict ingress mode:

```sh
for pod in $(kubectl -n kube-system get pods -l k8s-app=cilium -o name); do
  kubectl -n kube-system get "$pod" -o jsonpath='{.spec.nodeName}{"\n"}'
  kubectl -n kube-system exec "$pod" -c cilium-agent -- cilium-dbg config -r -o json | grep EnableEncryptionStrictModeIngress
done
```

If the ConfigMap says `true` and an agent still prints `false`, that agent has not restarted yet. Last, check that encrypted pod traffic still works:

```sh
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

The request prints `200`.

## Documented limits

The Cilium documentation lists these limits for strict ingress mode:

- It applies only to cluster-internal pod traffic to local endpoints. Traffic between node addresses is not protected.
- It relies on Cilium programs on every interface that can carry pod traffic. An interface that Cilium does not manage can let plain pod traffic in.
- It is not supported when Cilium is chained on top of another network plugin.

Strict egress mode, on the sending side, is the topic of module 30.

## Common pitfalls

> [!WARNING]
> - **Enabling strict ingress mode with IPsec.** It works only with WireGuard.
> - **Forgetting the agent restart.** The agents keep the configuration they loaded at start.
> - **Expecting strict ingress mode to protect traffic between node addresses.** It covers pod traffic only.
> - **Enabling `encryption.nodeEncryption` in Cilium 1.21.0-pre.4.** The agents crash, and the feature is deprecated upstream.
