---
draft: true
exam_objectives:
- Implementing Node and Pod Level Encryption
---
# Inspecting And Troubleshooting The Tunnel

The application cannot tell you whether its traffic is encrypted, because transparent encryption hides itself. You need to look at the node. This part shows the places where evidence lives: the status line, the `CiliumNode` annotations, the WireGuard peer list in the debug output and a packet capture on the tunnel interface. It then lists the failures that occur most often and what each one looks like.

## Evidence in the Kubernetes API

The cheapest evidence is in the cluster objects. The ConfigMap `cilium-config` holds the setting that the agents read.

```sh
kubectl -n kube-system get configmap cilium-config -o jsonpath='{.data.enable-wireguard}{"\n"}'
```

The value `true` means that the agents were told to use WireGuard. It does not mean that they succeeded. The next evidence confirms it: each `CiliumNode` carries the public key annotation only after its agent has created the interface and the key pair.

```sh
kubectl get ciliumnodes -o custom-columns='NODE:.metadata.name,KEY:.metadata.annotations.network\.cilium\.io/wg-pub-key'
```

Every node must show a key. A node without a key has an agent that failed to start WireGuard. Look at its log with `kubectl -n kube-system logs <cilium pod name>` to find the reason.

## The status line on every agent

Each agent reports its own view. Check all agents and not only one, because a single node with a failed agent breaks the tunnel for the pods on that node:

```sh
for pod in $(kubectl -n kube-system get pods -l k8s-app=cilium -o name); do
  kubectl -n kube-system exec "$pod" -- cilium-dbg status | grep Encryption
done
```

Each line must start with `Encryption: Wireguard`. A line that says the encryption is disabled means that the agent runs with the old configuration and needs a restart.

## The peer list

The debug output shows the WireGuard state of the interface. The documentation prints the `encryption` section as JSON:

```sh
kubectl -n kube-system exec ds/cilium -- cilium-dbg debuginfo --output json | jq .encryption
```

The section lists the interface name, the listen port, the number of peers and, for each peer, its public key, its endpoint, its allowed IP addresses and the time of the last handshake. Two conditions must hold for the traffic to flow. The public key of each peer must match the key that the remote node reports for itself. The allowed IPs of a peer must contain the pod addresses that run on that remote node.

A missing or very old `last-handshake-time` means that the two nodes have not completed a handshake. The usual causes are a firewall that blocks UDP port 51871 and a wrong node address.

## Capturing the traffic

You can capture the traffic on the node to prove that it passes the tunnel. The Cilium agent image is a small Linux image, so a capture tool may have to be installed first. Open a shell in an agent pod:

```sh
kubectl -n kube-system exec -it ds/cilium -- bash
```

Inside the shell, install a capture tool if the image has none, then capture on the tunnel device while you send a request from `shuttle` in another terminal:

```sh
apt-get update && apt-get -y install tcpdump
tcpdump -n -i cilium_wg0
```

The capture on `cilium_wg0` shows the inner pod-to-pod packets in clear form, because this is the point before encryption. A capture on the physical network interface of the node shows UDP datagrams with port 51871 and unreadable content. The difference between the two captures is the proof of encryption.

## Common failures

The failures below are the ones that show up in a real cluster:

- **The kernel has no WireGuard module.** The agent cannot create `cilium_wg0` and reports an error in its log. All nodes stay without keys.
- **UDP port 51871 is blocked.** The agents and the keys look correct, but no handshake time appears in the peer list, and cross-node connections time out.
- **Only some agents restarted.** A mixed state exists for a short time: some nodes encrypt and others do not. Traffic between them can fail until all agents run the same configuration.
- **Pods on the same node.** The test shows no packet on `cilium_wg0`. This is correct behaviour and not an error.
- **MTU problems.** WireGuard adds its own header, so the usable packet size is smaller. Cilium sets the pod MTU to allow for it, and in chained setups the chart option `cni.enableRouteMTUForCNIChaining` is needed.

## Disabling encryption

To switch back, upgrade with `--set encryption.enabled=false` and restart the agents. The `cilium_wg0` interface is removed and traffic flows plain again. Traffic can fail briefly while agents run different settings, so plan the change like any rollout.

## What you know now

You can prove that WireGuard is active from four angles: the ConfigMap, the node annotations, the agent status and the peer list. You know the capture that separates inner from outer packets, and you know the five failures and their signs.

The pod encryption option leaves one gap: the node itself. Traffic between nodes, or from a pod to a node, is still plain. Node-level traffic needs its own setting.

## Common pitfalls

- Checking only one agent and declaring success.
- Capturing on the wrong interface. The inner packets appear on `cilium_wg0`, and the encrypted ones on the physical interface.
- Using `kubectl exec` without `-it` for an interactive shell.
- Installing packages in an agent pod and expecting them to survive a restart. A new pod has a new filesystem.
