# Capturing Packets To Prove Encryption

The status says that encryption is on. A packet capture shows what the network really carries. This page uses `tcpdump` on a node to compare plain and encrypted traffic, and to find a flow that still crosses the node network in plain form.

## What each capture point shows

A packet from a pod to a pod on another node passes these points on the sending node:

- **`cilium_wg0`**: the WireGuard interface. Packets here are the plain pod packets, before encryption.
- **`eth0`**: the network interface of the node. With WireGuard, pod traffic leaves here as UDP on port 51871, and the payload cannot be read.

Traffic that Cilium does not encrypt takes another path. In the default tunnel mode, it goes through `cilium_vxlan` and leaves `eth0` as VXLAN: UDP on port 8472 with the original packet inside. VXLAN does not encrypt, so `tcpdump -A` prints the inner HTTP request as text.

With IPsec, the encrypted packets are ESP. In native routing mode you capture them on `eth0` with the filter `esp`. In tunnel mode, they travel inside VXLAN, so you capture `esp` on `cilium_vxlan`.

![Capture points on a node: plain on cilium_wg0, encrypted UDP 51871 or plain VXLAN 8472 on eth0](images/capture-points.svg)

## Get tcpdump onto the node

The Cilium agent runs in the host network of its node, so a capture inside the agent container sees the interfaces of the node. The agent image does not include `tcpdump`. Install it in the agent container of the node where you capture. It stays until that agent pod restarts.

Find the agent on the node that runs `probe`:

```sh
NODE=$(kubectl -n starfleet get pods -l app=probe -o jsonpath='{.items[0].spec.nodeName}')
AGENT=$(kubectl -n kube-system get pods -l k8s-app=cilium --field-selector spec.nodeName="$NODE" -o name)
kubectl -n kube-system exec "$AGENT" -c cilium-agent -- sh -c 'apt-get update && apt-get -y install tcpdump'
```

Always run the capture with `timeout`, so that it ends on its own.

## Capture the encrypted traffic

Capture WireGuard traffic on `eth0` while `shuttle` sends a request from the other node. Start the capture, then send the request from a second terminal:

```sh
kubectl -n kube-system exec "$AGENT" -c cilium-agent -- timeout 15 tcpdump -n -i eth0 udp port 51871
```

```sh
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

The capture shows UDP packets between the two node addresses on port 51871. Repeat the capture on `cilium_wg0` with the filter `tcp port 9898`. Now you see the TCP packets between the two pod addresses, because this is the point before encryption.

The flag `-A` prints the payload as text. On `eth0` with port 51871, the payload is unreadable. That is the proof.

## Find a plain flow

Encryption covers only the flows that it is set up for. With pod encryption alone, a pod on the host network that calls a pod on another node sends plain traffic. In tunnel mode, that traffic leaves as VXLAN on UDP port 8472.

Capture VXLAN on the probe node and print the payload:

```sh
kubectl -n kube-system exec "$AGENT" -c cilium-agent -- timeout 15 tcpdump -n -A -i eth0 udp port 8472
```

If a host-network client calls `probe` during the capture, the output contains its HTTP request in plain text: the request line, the `Host` header and every other header. Read the client address in the inner packet: it is a node address, not a pod address. That tells you which client sends it.

This is the gap that node encryption closes. With `encryption.nodeEncryption=true`, the same request goes through `cilium_wg0` and leaves as UDP on port 51871.

## Read a capture correctly

- No packets at all: the two pods may run on the same node, or you capture on the wrong node.
- UDP 51871 only, and nothing readable on `eth0`: the flow is encrypted.
- UDP 8472 with readable text: the flow crosses the network in plain form.
- ESP packets: the cluster uses IPsec.

## Common pitfalls

> [!WARNING]
> - **Capturing on `cilium_wg0` and calling the result plain.** Packets on that interface are always plain. Capture on `eth0` to see what the network carries.
> - **Filtering only on `tcp port 9898` on `eth0`.** In tunnel mode, plain pod traffic is wrapped in VXLAN, so it shows as UDP 8472 and the filter misses it.
> - **Capturing on a node that does not carry the traffic.** Pods on the same node never use the tunnel.
> - **Leaving `tcpdump` running.** Use `timeout`, so that the command ends.
