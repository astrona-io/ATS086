---
draft: true
exam_objectives:
- Implementing Node and Pod Level Encryption
---
# Node Encryption And IPsec

The pod encryption option protects traffic between pods. It does not protect traffic that starts or ends at the node itself. A pod that calls a service on the host network, a node that calls a pod and two nodes that talk to each other still use plain packets. This module closes that gap, and it also covers the second encryption method in Cilium, IPsec (Internet Protocol Security).

The module has four parts. The first part explains node-to-node encryption with WireGuard, its scope and its limits. The second part explains IPsec: how the keys are stored in a Secret, how the agents use them, how a key is rotated and how to see the encrypted packets. A graded lab follows the second part. The third part compares the encryption approaches, and the fourth part follows traffic that passes through a Service. The summary closes the module.

## Learning objectives

After this module you can:

- Name the traffic that pod encryption leaves unprotected.
- Enable node-to-node encryption with the Helm value that adds it to WireGuard.
- Explain why the control-plane nodes are opted out by default and how the opt-out label works.
- State the known limits of node-to-node encryption.
- Create the Secret that IPsec needs, in the required format and namespace.
- Explain what the plus sign in the key ID does.
- Describe the key rotation steps and the key ID range.
- Show IPsec traffic with a packet capture and choose between IPsec and WireGuard.

## Before you start

You need to know what pod encryption with WireGuard does, what a Secret is and how to read a ConfigMap.

Your playground is a two-node kind cluster with Cilium 1.20.2. WireGuard pod encryption is already on. Node-to-node encryption is not. The workloads are:

| Namespace | Object | What it is |
| --- | --- | --- |
| `starfleet` | Deployment `probe` and Service `probe` | A small HTTP server on port 9898 |
| `starfleet` | Pod `shuttle` | A client pod with `curl`, scheduled on a different node than `probe` |

Launch the playground:

<!-- astrona:playground -->

Check the starting state:

```sh
kubectl -n kube-system get configmap cilium-config -o jsonpath='{.data.enable-wireguard}{"\n"}'
kubectl -n kube-system get configmap cilium-config -o jsonpath='{.data.encrypt-node}{"\n"}'
```

The first command prints `true`. The second prints `false`, because node encryption is off.

## Terms used in this module

- **Node-to-node encryption** extends WireGuard to traffic between nodes, from pods to nodes and from nodes to pods.
- **Opt-out label** is a node label that tells Cilium not to encrypt node traffic for that node.
- **IPsec** is a suite of protocols that encrypts IP packets. Cilium uses the kernel implementation with ESP (Encapsulating Security Payload).
- **Pre-shared key (PSK)** is a secret that both ends hold before they connect.
- **Key ID** is the number at the start of the key line. It tells the agents which key is current.

## What you will have built at the end

The playground cluster has WireGuard with node encryption enabled. You can read the setting in the ConfigMap and the status on every agent. You also know how the same protection is built with IPsec and what the Secret must contain.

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

## Where this module fits in a real cluster

In a real cluster, the choice of encryption is made once, early, because the change restarts every agent and briefly affects traffic. Decide the method, the scope and the rotation plan before the cluster carries production traffic. The playground lets you rehearse the change safely, so that you know the commands and the checks when you run them on a live cluster.

After the module, repeat the checks in a second cluster that you build yourself. Doing the steps without the text in front of you is the best test of what you learned.

## Common pitfalls

- Expecting pod encryption alone to protect node traffic.
- Enabling node encryption without WireGuard, which it needs.
- Creating the IPsec Secret in a namespace other than the one where Cilium runs.
- Forgetting that the agents must restart after a configuration change.
