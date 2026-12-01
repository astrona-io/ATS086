# Capturing Packets To Prove Encryption

The status says that encryption is on. A packet capture shows what the network really carries. This page uses `tcpdump` on a node to compare plain and encrypted traffic, and to find a flow that still crosses the node network in plain form.

## What each capture point shows

A packet from a pod to a pod on another node passes these points on the sending node:

- **`cilium_wg0`**: the WireGuard interface. Packets here are the plain pod packets, before encryption.
- **`eth0`**: the network interface of the node. With WireGuard, pod traffic leaves here as UDP on port 51871, and the payload cannot be read.

Traffic that Cilium does not encrypt leaves `eth0` as it is. With pod encryption alone, that is traffic between two node addresses, for example from a host-network client to a host-network server on another node. It shows on `eth0` as plain TCP on the port of the server, so `tcpdump -A` prints the HTTP request as text.

In the default tunnel mode, Cilium wraps pod traffic between nodes in VXLAN (UDP port 8472). With WireGuard on, the VXLAN packets go through `cilium_wg0` and travel inside WireGuard, so they do not show on `eth0` as UDP 8472.

With IPsec, the encrypted packets are ESP. In native routing mode you capture them on `eth0` with the filter `esp`. In tunnel mode, they travel inside VXLAN, so you capture `esp` on `cilium_vxlan`.

![Capture points on a node: plain on cilium_wg0, encrypted UDP 51871 or plain node-to-node TCP on eth0](images/capture-points.svg)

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

Encryption covers only the flows that it is set up for. With pod encryption alone, Cilium encrypts traffic to pods on other nodes, but not traffic between two node addresses. A host-network client that calls a host-network server on another node sends such a flow: no pod address is involved, so the request leaves `eth0` as plain TCP.

Say a host-network server `beacon` listens on TCP port 7070 on the probe node. Capture that port on the node and print the payload:

```sh
kubectl -n kube-system exec "$AGENT" -c cilium-agent -- timeout 15 tcpdump -n -A -i eth0 tcp port 7070
```

If a host-network client calls `beacon` during the capture, the output contains its HTTP request in plain text: the request line, the `Host` header and every other header. Both addresses are node addresses, not pod addresses. That tells you which client sends it.

WireGuard pod encryption does not close this gap. The option `encryption.nodeEncryption` that once covered it is deprecated upstream and not used in this course (module 20 explains why). Protect such traffic in the application, for example with TLS.

## Read a capture correctly

- No packets at all: the two pods may run on the same node, or you capture on the wrong node.
- UDP 51871 only, and nothing readable on `eth0`: the flow is encrypted.
- TCP on the port of the server, with readable text: the flow crosses the network in plain form.
- ESP packets: the cluster uses IPsec.

## Common pitfalls

> [!WARNING]
> - **Capturing on `cilium_wg0` and calling the result plain.** Packets on that interface are always plain. Capture on `eth0` to see what the network carries.
> - **Looking for plain traffic on UDP 8472 while WireGuard is on.** Cilium sends the tunnel traffic through WireGuard, so VXLAN does not show on `eth0`. Look for traffic between node addresses instead.
> - **Capturing on a node that does not carry the traffic.** Pods on the same node never use the tunnel.
> - **Leaving `tcpdump` running.** Use `timeout`, so that the command ends.
