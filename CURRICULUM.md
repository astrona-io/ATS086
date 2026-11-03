# Curriculum And Authoring Plan

Exam: Certified Kubernetes Network Engineer (CKNE). Domain: Network Security and Policy (25%).
Source: [official curriculum](https://training.linuxfoundation.org/kubernetes-network-engineer-program/), checked 2026-10-10.
Objectives are attributed to The Linux Foundation and CNCF.

Under development; curriculum is provisional.

| Section | Official objective | Modules | Status |
| --- | --- | --- | --- |
| 010 | Securing Traffic with Network Policies | The NetworkPolicy Model And Default Deny; Selecting Peers And Ports; Cilium Network Policies And Layer 7 Rules; Observing And Troubleshooting Policy | Built, labs untested |
| 020 | Implementing Node and Pod Level Encryption | Transparent Encryption With WireGuard; Node Encryption And IPsec; Verifying And Hardening Encryption | Built, labs untested |
| 030 | Managing TLS Certificates for Gateway API | TLS Termination On A Gateway Listener; Issuing Gateway Certificates With cert-manager; HTTPS Redirects, Several Hostnames And Certificate Checks | Built, labs untested |
| 040 | Implementing Pod-level Authentication and Authorization | Pod Identity And Mutual TLS; Authorizing Pod Requests; Pod Identity With ServiceAccount Tokens And RBAC; End-User Authentication With JWT | Built, labs untested |

Every module has a playground and a graded lab. Every section has a capstone
lab and a `quiz.yaml`. `sections/final-domain-quiz.yaml` covers the domain.

Open items:

- Run every lab and playground, then remove the UNTESTED marks.
- Review the pages and remove `draft: true`.
- Recheck the curriculum and tool versions before publishing; the exam is under development.
- Publish only after the maintainer approves the content.
