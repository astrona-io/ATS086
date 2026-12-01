# Encryption And The Service Path

Applications rarely call a pod by its IP address. They call a Service, and the cluster turns the Service address into a pod address. This page follows one request from the client to the backend and shows where encryption applies, so you can say which packets on the wire are protected.

## The path of one request

The `shuttle` pod sends a request to the Service `probe`, which has a cluster IP address. Cilium translates the Service address into the address of one backend pod. This happens in the kernel of the client node, before the packet leaves the node. The backend pod can run on the same node or on another node.

So the packet that leaves the client node already has the backend pod address as its destination. That is why pod encryption covers Service traffic: Cilium sees a packet from one pod to another pod.

## Same node and other node

If both pods run on the same node, the packet never reaches the node network, so there is nothing to encrypt. If the pods run on different nodes, the packet crosses the node network, and Cilium encrypts it. The application cannot tell the difference.

Find where the pods of the playground run:

```sh
kubectl -n starfleet get pods -o wide
```

The `NODE` column shows whether `shuttle` and `probe` share a node. A test of encryption needs pods on different nodes.

## Traffic that is not pod to pod

Some paths do not match the pod-to-pod case:

- A pod that talks to an address outside the cluster. The traffic leaves through the node and is not encrypted by Cilium.
- A pod that uses the host network. Its traffic comes from the node address. In tunnel mode, its requests to a pod on another node travel in the tunnel and are encrypted. Its requests to another node address stay plain.
- A client outside the cluster that calls a NodePort. The request arrives at the node address first, and the part between the client and the node is not encrypted.

Traffic to a node address does not use the tunnel, so WireGuard pod encryption does not cover it. Protect it in the application, for example with TLS.

## Tunnel mode and native routing

Cilium carries pod traffic between nodes either in an overlay tunnel (VXLAN or Geneve) or by native routing. Encryption works in both modes. Every extra header makes the largest usable packet smaller. A wrong packet size shows as large responses that stall while small requests work.

```sh
kubectl -n starfleet exec shuttle -- cat /sys/class/net/eth0/mtu
```

The command prints the MTU (maximum transmission unit) of the pod interface in bytes. Cilium lowers it when you enable encryption, so a smaller value after the change is normal.

## Checking one flow

To show that a flow between two pods is protected:

1. Confirm that the source pod and the destination pod run on different nodes.
2. Confirm that both agents report encryption and the right number of peers.
3. Prove that the traffic uses the encrypted path, for example with the byte counters of `cilium_wg0` or a packet capture on the node interface.

A flow that fails the first step does not test encryption. A flow that leaves the cluster is not covered.

## Common pitfalls

> [!WARNING]
> - **Testing encryption with two pods on one node.** The packet never leaves the node, so the test proves nothing.
> - **Assuming that all traffic of a pod is encrypted.** Traffic that leaves the cluster is not.
> - **Setting the MTU by hand after enabling encryption.** Cilium adjusts it, and a wrong manual value breaks large transfers.
