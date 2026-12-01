# Implementing Pod-level Authentication and Authorization

Picture two pods in the same cluster. One holds customer data, and the other is a small batch job. Out of the box, the batch job can call the data service, and nothing proves which pod sent the request. Network rules can block an address, but an address is not an identity. Pods come and go, and their addresses change with them.

This section gives each workload a real identity and uses it to decide who may talk to whom. Istio issues every workload a certificate whose name comes from its ServiceAccount. Mutual TLS proves that name on every connection. An AuthorizationPolicy then allows or denies requests by caller identity, method, path and port. A JSON Web Token (JWT) adds the identity of the end user. Kubernetes RBAC decides what a pod's own ServiceAccount may do with the API server.

## What you will learn

The section moves from proving identity to using it:

- **Mutual TLS Between Workloads.** How istiod issues and rotates SPIFFE certificates, how to inspect them, and how PeerAuthentication modes, scopes and port exceptions work together with a DestinationRule. You also meet ambient mode, SPIRE and Cilium mutual authentication as other ways to get workload identity.
- **Authorizing Workload Identity.** Write AuthorizationPolicy rules by principal, namespace, method, path, port and `when` condition. Learn the evaluation order of the actions, and the difference between a policy with no rules and a policy with an empty rule.
- **Pod Identity With ServiceAccount Tokens And RBAC.** Read the token a pod receives, call the API server with it, grant a narrow Role, and limit tokens that a pod does not need.
- **End-User Authentication With JWT.** Verify tokens with a RequestAuthentication, require them with an AuthorizationPolicy, and tell a `401` from a `403`.

## How this section works

Each module has its own playground: a private `kind` cluster that runs Kubernetes v1.37. The mesh modules add Istio 1.31.4 in sidecar mode. Start the playground from the first page of the module and keep it running while you read, because every page has commands to try.

When a page teaches a skill you can be graded on, a lab comes right after it. A lab gives you a short task in a fresh cluster and checks the result with real requests from client pods. Each module ends with a summary and a short knowledge check. A capstone lab combines the skills of the section.

## By the end of this section

You will be able to:

- read the SPIFFE ID of a workload and the certificate that istiod issued for it;
- require strict mutual TLS for a namespace, open one port for plain clients, and repair a client that sends plain text;
- write ALLOW and DENY policies that let one identity in, block writes and guard a path with a header condition;
- tell a `403` from a reset connection and find which rule caused it;
- grant one ServiceAccount a least-privilege Role and test it with `kubectl auth can-i`;
- require a valid JWT on a workload and explain why a request without a token passes until a policy requires one.
