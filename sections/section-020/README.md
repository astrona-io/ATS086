---
draft: true
exam_objectives:
- Implementing Node and Pod Level Encryption
---
# Implementing Node and Pod Level Encryption

This section covers transparent encryption of traffic between nodes. It explains how Cilium agents build WireGuard tunnels, which traffic they cover, how node-to-node encryption closes the gap for node traffic and how IPsec uses a key Secret and a rotation procedure. The exercises use a two-node cluster and require WireGuard support in the kernel of the host.

Each module has a landing page, several reading parts and a summary. The readings use a private playground for hands-on steps. Each module has one graded lab, and the section ends with a capstone lab and a knowledge check.

## Modules

**Transparent Encryption With WireGuard**

- Explain how agents create keys and peers.
- Name the interface, port and protocol.
- State which traffic is encrypted.
- Read the status line and the peer count.

**Node Encryption And IPsec**

- Explain the control-plane opt-out.
- Enable node-to-node encryption.
- Create the IPsec key Secret.
- Describe key rotation.

**Verifying And Hardening Encryption**

- Read WireGuard status and peers.
- Capture packets to prove that traffic is encrypted.
- Enable strict mode.
- Recognize key, packet size and failure signs.

## Labs and quiz

The labs are marked UNTESTED: they passed static checks and have not been run. The capstone lab combines the skills of the section. The quiz has single-choice questions and a pass score of 70 percent.
