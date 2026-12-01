<p align="center">
  <a href="https://astrona.io/courses/certified-kubernetes-network-engineer-ckne">
    <img src="https://astrona.io/courses/certified-kubernetes-network-engineer-ckne/domains/ATS086.svg" alt="ATS086: Network Security and Policy, part of the Certified Kubernetes Network Engineer course on Astrona" width="100%">
  </a>
</p>

# Certified Kubernetes Network Engineer (CKNE) - Network Security and Policy (ATS086)

Learn to control, encrypt and authenticate the traffic inside a Kubernetes cluster. This course covers the Network Security and Policy domain of the Certified Kubernetes Network Engineer (CKNE) exam, which is 25% of the score.

You read how each control works, try it in your own playground, and then prove it in a graded lab. Take the course on [Astrona](https://astrona.io/courses/certified-kubernetes-network-engineer-ckne).

## What you will learn

**Network policies.** Isolate pods with NetworkPolicy and CiliumNetworkPolicy, write Layer 7 and DNS-name rules, and find dropped flows with Hubble and the Hubble UI.

- The NetworkPolicy Model And Default Deny
- Selecting Peers And Ports
- Cilium Network Policies And Layer 7 Rules
- Observing And Troubleshooting Policy
- Edge Cases And Cluster-Wide Policies

**Node and pod encryption.** Encrypt traffic between nodes with Cilium WireGuard and IPsec, rotate keys, and prove the result on the wire.

- Transparent Encryption With WireGuard
- Node Encryption And IPsec
- Verifying And Hardening Encryption

**TLS for Gateway API.** Terminate, issue, pass through and verify certificates on a Gateway with Envoy Gateway and cert-manager.

- Terminate TLS On A Gateway
- Issue Gateway Certificates With cert-manager
- Redirects And Several Certificates
- Backend TLS, Passthrough And Client Certificates

**Pod authentication and authorization.** Give workloads an identity with Istio mutual TLS, authorize them, and check ServiceAccount tokens and JWTs.

- Mutual TLS Between Workloads
- Authorizing Workload Identity
- Pod Identity With ServiceAccount Tokens And RBAC
- End-User Authentication With JWT

## How the course works

- **Reading pages** explain one idea at a time, with real commands and output.
- **Playgrounds** are private, ungraded environments for following along. They run on kind (Kubernetes in Docker) with Kubernetes v1.37.
- **Labs** give you an exam-style task in a fresh environment and grade the result.
- **Knowledge checks** close each module with a short quiz.

You start playgrounds and labs with the `astrona` CLI, and work in a browser workspace with a terminal ready to use. Environments that run Cilium also open the Hubble UI in a browser tab.

## Contributing

Found a mistake or want to improve something? See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

Created by Astrona.io. Course content is licensed under [CC BY-NC-SA 4.0](LICENSE-CONTENT), and code under [AGPL v3](LICENSE). See [NOTICE](NOTICE) for details.
