---
draft: true
exam_objectives:
- Implementing Node and Pod Level Encryption
---
# Encryption And The Service Path

Applications rarely call a pod by its IP address. They call a Service, and Kubernetes turns the Service address into a pod address. This part follows one request from the client to the backend and shows where encryption applies, so you can say which packets on the wire are protected.

## The path of one request

A client in the `shuttle` pod sends a request to the Service `probe`, which has a cluster IP address. The connection is translated to the address of one backend pod. With Cilium, the translation happens in the datapath of the client node, in the kernel, before the packet leaves the pod network. The backend pod can be on the same node or on another node.

The packet that leaves the client node already has the backend pod address as its destination. That is why encryption keyed on pod addresses covers Service traffic: the plugin sees a packet between two pods.

## Same node and other node

If both pods run on the same node, the packet never uses the node network, so there is nothing for encryption to protect. If the pods run on different nodes, the packet crosses the node network and the agent encrypts it. The application cannot tell the difference.

<!-- astrona:playground:renew -->

Find where the pods of the playground run.

```sh
kubectl -n starfleet get pods -o wide
```

The `NODE` column shows whether `shuttle` and `probe` share a node. A test that wants to show encryption must use pods on different nodes.

## Traffic that is not pod to pod

Some paths do not match the pod-to-pod case. Traffic from a pod to an address outside the cluster leaves through the node and is not encrypted by the node-to-node option. Traffic to a pod that uses the host network goes to the node address, not a pod address. Traffic from a client outside the cluster to a NodePort arrives on the node address first.

When node encryption is enabled, traffic that has a node address at one end is also covered between cluster nodes. Traffic that leaves the cluster is still outside it.

## Tunnel mode and routing mode

Cilium can carry pod traffic in an overlay tunnel, using VXLAN or Geneve, or route it directly. Encryption works in both modes, but the packet carries more headers with the overlay, so the usable packet size is smaller. A wrong packet size shows as slow or stalled transfers of large responses, while small requests work.

```sh
kubectl -n starfleet exec shuttle -- cat /sys/class/net/eth0/mtu
```

The command prints the packet size limit, in bytes, of the pod interface. Compare it before and after you enable encryption. Cilium sets it for you, so a difference is normal and a manual setting is rarely needed.

## Checking one flow for exposure

To show that a flow is protected, follow three steps. Confirm that source and destination pods run on different nodes. Confirm that both agents report encryption and the right peer count. Capture on the physical interface of one node and confirm that the traffic is UDP on the tunnel port, with no readable request.

A flow that fails the first step is not a test of encryption, and a flow that leaves the cluster is not covered by the option.

## What you know now

Service addresses are translated before the packet leaves the node, so pod-to-pod encryption covers Service traffic across nodes. Traffic between pods on one node is not encrypted because it never crosses the network. Host-network, external and NodePort paths need separate attention, and the overlay changes the packet size.

## Common pitfalls

> [!WARNING]
> - **Testing encryption with two pods on one node.** The packet never leaves the node, so the test proves nothing.
> - **Assuming that all traffic from a pod is encrypted.** Traffic that leaves the cluster is not.
> - **Setting the packet size by hand after enabling encryption.** Cilium adjusts it, and a wrong manual value breaks large transfers.
