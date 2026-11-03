---
draft: true
exam_objectives:
- Implementing Node and Pod Level Encryption
---
# Capturing Packets To Prove Encryption

The status says that encryption is on. A packet capture shows what the network actually carries. This part captures traffic on a node, first on the WireGuard interface and then on the network interface of the node, and compares the two.

## Where to capture

On a node, a pod packet is plain text on the Cilium interfaces. After WireGuard encrypts it, the packet leaves through the node interface as a UDP packet to port 51871. Capturing on the WireGuard interface shows the plain packet. Capturing on the node interface shows the encrypted packet.

The agent image does not include `tcpdump`. Install it in the agent container of the node where you capture. The installation lasts until the agent pod restarts.

<!-- astrona:playground:renew -->

```sh
kubectl -n kube-system exec ds/cilium -c cilium-agent -- sh -c 'apt-get update && apt-get -y install tcpdump'
```

## Capture on the WireGuard interface

Start a capture of the port 9898 traffic on `cilium_wg0`. Use a timeout so that the command ends by itself.

```sh
kubectl -n kube-system exec ds/cilium -c cilium-agent -- timeout 20 tcpdump -n -i cilium_wg0 tcp port 9898
```

While the capture runs, send requests from `shuttle` in a second terminal.

```sh
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

The capture lists TCP packets between the pod addresses. They are plain on this interface, because this is the point before encryption. The capture only shows traffic if the `shuttle` and `probe` pods run on different nodes and the agent that you chose is on one of them. If it prints nothing, capture in the other agent pod.

## Capture on the node interface

The node interface of a kind node is usually `eth0`. Capture the encrypted packets by filtering on the WireGuard port.

```sh
kubectl -n kube-system exec ds/cilium -c cilium-agent -- timeout 20 tcpdump -n -i eth0 udp port 51871
```

Repeat the request from `shuttle`. The capture shows UDP packets between the two node addresses on port 51871, and no TCP packets for port 9898. A capture on `eth0` with `tcp port 9898` shows nothing for pod traffic. That is the proof: the pod traffic does not appear in plain form on the node interface.

## What you know now

Capturing on `cilium_wg0` shows plain pod packets. Capturing on the node interface shows UDP packets on port 51871 and no plain traffic for the pods. The proof is the absence of port 9898 packets on the node interface. Strict mode turns this absence into a rule.

## Common pitfalls

> [!WARNING]
> - **Capturing on the wrong interface.** On `cilium_wg0` the traffic is always plain.
> - **Capturing on a node that does not carry the traffic.** Pods on the same node never use the tunnel.
> - **Leaving `tcpdump` running.** Use `timeout` so that the command ends.
