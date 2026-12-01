# Implementing Node and Pod Level Encryption

Picture two pods on two different nodes. When one pod sends a request to the other, the packet leaves the first node and crosses the network between the nodes. Out of the box, Kubernetes sends that packet in plain form: anyone who can read the network can read the request, its headers and its body.

Transparent encryption changes this without any change to the application. The network plugin, here Cilium, encrypts each packet before it leaves the node and decrypts it on the other node. Cilium can do this with WireGuard, a modern tunnel with keys that the nodes manage themselves, or with IPsec, the older standard that uses a pre-shared key.

Encryption is easy to switch on and easy to get wrong. Some traffic is not covered, a running agent can keep an old setting, and a working application proves nothing about the wire. In this section, you learn how to turn encryption on, what it covers, and how to prove that it works.

## What you will learn

The section moves from pod traffic to node traffic and then to proof:

- **Transparent Encryption With WireGuard.** How Cilium creates a WireGuard key pair on every node and shares the public keys, which traffic the tunnel covers and which it does not, how to read the encryption status of each agent, and how encryption and network policy work together.
- **Strict Ingress And IPsec.** See which flows WireGuard covers in tunnel mode, and drop plain pod traffic on the receiving node with strict ingress mode. Set up IPsec with a key Secret, rotate the key without downtime, and choose between WireGuard, IPsec and a service mesh.
- **Verifying And Hardening Encryption.** Read what each agent loaded, prove encryption on the wire with `tcpdump`, find traffic that still crosses the network in plain form, and drop unencrypted pod traffic with strict mode.

## How this section works

Each module has its own playground: a private `kind` cluster with two nodes that runs Kubernetes v1.37 and Cilium. Start it from the first page of the module and keep it running while you read, because every page has commands to try. Encryption needs kernel support for WireGuard or IPsec on the machine that runs the container engine.

When a page teaches a skill you can be graded on, a lab comes right after it. A lab gives you a short task in a fresh cluster and checks your result. Each module ends with a summary and a short knowledge check, and the section ends with a capstone lab that combines the skills.

## By the end of this section

You will be able to:

- enable WireGuard encryption with Helm values and confirm on every agent that it runs, with its interface, port and peers;
- explain which traffic WireGuard encrypts, and why traffic between pods on the same node is not encrypted;
- explain which flows WireGuard covers in tunnel mode, and enable strict ingress mode;
- create the IPsec key Secret and rotate the key with the next key ID;
- prove encryption with `tcpdump` on the node, and enable strict mode so that unencrypted pod traffic is dropped.
