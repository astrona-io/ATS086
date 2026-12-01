# Summary

A Kubernetes cluster allows all pod-to-pod traffic until a policy says otherwise. The NetworkPolicy object in `networking.k8s.io/v1` is the standard way to restrict it. The API server only stores the object. The network plugin on each node, Cilium in this module, reads it and drops the traffic that no rule allows. A cluster whose plugin does not support policies accepts the object and enforces nothing.

A policy selects pods in its own namespace with a `podSelector`. Once at least one policy selects a pod for a direction, the pod is isolated in that direction and accepts only what the allow rules of all selecting policies permit. The rules add together. No rule subtracts, so there is no deny rule, and a pod can only lose access when a policy is changed or deleted. A connection between two pods needs both ends: the egress side of the source and the ingress side of the destination must each allow it.

A default deny policy has an empty `podSelector` and no rules. It isolates every pod in the namespace for the directions listed in `policyTypes`. Narrow allow policies then open single connections, each with a peer and a port. An allow-all policy, with one empty rule, opens a direction completely even when other policies select the same pods. Reply packets of an allowed connection pass without extra rules, because the plugin tracks the connection.

Labels decide which policies apply to a pod. A changed label can silently move a pod out of a policy, or into one, and its IP address stays the same. A blocked connection shows as a timeout, because the packets are dropped. A refused connection proves the packet reached the pod. A Service with no endpoints and a pod that is not ready look like a block from the client, so check them before you blame a policy, and always test with one client that must succeed and one that must fail.

Key facts to remember:

- A pod that no policy selects accepts all traffic.
- `policyTypes` decides which directions become isolated; without it, `Ingress` is always set and `Egress` only when egress rules exist.
- Allow rules from several policies form a union; both ends of a connection must allow it.
- `ingress: [{}]` allows everything in; no `ingress` field with `Ingress` listed allows nothing.
- Egress default deny also blocks name resolution.
- A policy drop is a timeout (`curl` exit code 28); a refusal (exit code 7) means the packet arrived.
- Policies act on layers 3 and 4: pods, namespaces, IP ranges and ports. TCP and UDP are always supported, SCTP only when the plugin supports it.

<!-- astrona:playground:destroy -->
