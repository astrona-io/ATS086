---
draft: true
exam_objectives:
- Implementing Node and Pod Level Encryption
---
# Transparent Encryption With WireGuard

Pod traffic in a Kubernetes cluster is not encrypted by default. When a pod on one node sends a packet to a pod on another node, the packet travels across the node network in plain form. Anyone who can capture traffic on that network, or on a switch or virtual network between the nodes, can read the content. Application-level TLS (Transport Layer Security) protects the content only for applications that use it.

Transparent encryption moves this protection into the network plugin. The plugin encrypts packets between nodes without any change in the application, and decrypts them on the other node. The application sees the same plain connection as before. This module explains how Cilium does it with WireGuard, a kernel-level virtual private network (VPN) protocol.

The module has four parts. The first part explains what WireGuard is, how the Cilium agents build a mesh of tunnels and which traffic they cover. The second part enables it, reads the status and checks the result in the datapath. A graded lab follows the second part. The third part covers keys and session keys, and the fourth part shows how encryption and network policy work together. The summary closes the module.

## Learning objectives

After this module you can:

- Explain why pod-to-pod traffic between nodes is plain text without encryption.
- Describe how a Cilium agent creates its WireGuard key pair and shares the public key.
- Name the interface, the port and the protocol that WireGuard uses in Cilium.
- State which traffic WireGuard encryption covers and which traffic it does not.
- Enable WireGuard with the two Helm values and say which ConfigMap key changes.
- Read the encryption line of the agent status and explain the peer count.
- Name the kernel requirement and the symptom when it is not met.

## Before you start

You need to know how pods communicate across nodes, what a DaemonSet is and how to run `kubectl exec` in a pod.

Your playground is a two-node kind cluster with Cilium 1.20.2 as the network plugin. WireGuard is not enabled at the start. The cluster has these workloads:

| Namespace | Object | What it is |
| --- | --- | --- |
| `starfleet` | Deployment `probe` and Service `probe` | A small HTTP server on port 9898 |
| `starfleet` | Pod `shuttle` | A client pod with `curl`, scheduled on a different node than `probe` |

The two workloads run on different nodes on purpose, because only traffic that crosses a node boundary is encrypted. Launch the playground and keep it running while you read the parts:

<!-- astrona:playground -->

Check the starting state. First list where each pod runs, then check that the request works:

```sh
kubectl -n starfleet get pods -o wide
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

The `NODE` column shows two different node names. The request prints `200`. Now look at the agent status to see that no encryption is active:

```sh
kubectl -n kube-system exec ds/cilium -- cilium-dbg status | grep Encryption
```

The line shows that encryption is disabled. After you enable WireGuard, the same command prints a line that starts with `Encryption: Wireguard`.

## Kernel requirement

WireGuard runs in the Linux kernel. The kernel of each node must include the WireGuard module (`CONFIG_WIREGUARD=m` on Linux 5.6 and newer, or an out-of-tree module on older kernels). A kind node is a container, so it uses the kernel of the machine that runs the container engine. If that kernel has no WireGuard support, the Cilium agent cannot create the `cilium_wg0` interface and reports an error at start. This is a property of the machine and not of the course environment.

## Terms used in this module

- **Transparent encryption** is encryption that the network plugin applies, so the application needs no change.
- **WireGuard** is a VPN protocol implemented in the Linux kernel. It uses public-key cryptography, a UDP transport and one virtual interface per node.
- **Peer** is a remote WireGuard endpoint. Each node has one peer for every other node.
- **Public key and private key** form a key pair. A node signs and decrypts with the private key. Other nodes use the public key to send to it.
- **`CiliumNode`** is the custom resource in which Cilium stores per-node data, including the WireGuard public key.

## What you will have built at the end

At the end of the module, the two nodes have a WireGuard tunnel between them. The request from `shuttle` to `probe` still returns `200`, now through the tunnel. The agent status names WireGuard and lists one peer. You will also know that the application did not change, and what the status line means.

## How to work with the playground

The playground is a disposable cluster. Nothing you do in it affects another environment, and it is removed when you finish the module. This means you can make mistakes on purpose and learn from the result.

Work in this order:

1. Read the module text first, so that the terms are known before you type a command.
2. Connect `kubectl` to the playground cluster with the kubeconfig that Astrona prints for it.
3. Check the starting state before you change anything. Write down what you see, so that you can compare it later.
4. Make one change at a time. After each change, run the command that shows its effect.
5. Save every configuration to a file first, then apply the file. A saved file can be read again, changed and applied again.
6. When something does not work, read the object with `kubectl describe` and the events at the end of its output before you guess.

The playground has no task and no grading. A graded lab follows the module and uses a separate environment. In the lab, a validation script checks the result with the same kind of commands that you use here.

## Why the order matters

Network and security settings often fail silently. A policy that has a typo in a label still applies, and it selects nothing. A tunnel that is configured but blocked by a firewall still shows a correct configuration. For this reason, each part ends with a check that shows the effect of the change and not only the setting. Get used to proving the effect with a request, a status line or a log line, because a configuration file alone proves nothing.

## Common pitfalls

- Enabling WireGuard on a machine whose kernel has no WireGuard module.
- Testing with two pods on the same node. Traffic that stays on one node is not encrypted, and the test proves nothing.
- Blocking UDP port 51871 between nodes with a firewall, so the tunnel never completes.
- Reading a working application as proof of encryption. The application works the same with and without it.
