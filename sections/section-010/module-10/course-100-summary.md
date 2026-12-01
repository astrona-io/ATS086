---
draft: true
exam_objectives:
- Securing Traffic with Network Policies
---
# Summary

A Kubernetes cluster allows all pod-to-pod traffic until a policy says otherwise. The NetworkPolicy object in `networking.k8s.io/v1` is the standard way to restrict it. The API server only stores the object. The network plugin on each node, Cilium in this module, reads it and drops the traffic that no rule allows. A cluster whose plugin does not support policies accepts the object and enforces nothing.

## What you learned

A policy selects pods in its own namespace with a `podSelector`. Once at least one policy selects a pod for a direction, the pod is isolated in that direction and accepts only what the allow rules of all selecting policies permit. The rules add together. No rule subtracts, so there is no deny rule, and a pod can only lose access when a policy is changed or deleted.

A default deny policy is a policy with an empty `podSelector` and no rules. It isolates every pod in the namespace for the directions listed in `policyTypes`. Narrow allow policies then open single connections, each with a peer and a port. Reply packets of an allowed connection pass without extra rules, because the plugin tracks the connection.

A blocked connection shows as a timeout, because the packets are dropped. A Service with no endpoints and a pod that is not ready look the same from the client, so check the endpoints and the readiness before you blame a policy. Always test with one client that must succeed and one that must fail.

- A pod that no policy selects accepts all traffic.
- `policyTypes` decides which directions become isolated.
- Allow rules from several policies form a union.
- Egress default deny also blocks name resolution.
- Policies act on layers 3 and 4: pods, namespaces, IP ranges and ports.

Labels decide which policies apply to a pod, because every policy selects pods with a `podSelector`. A changed label can silently move a pod out of a policy, or into one. Testing then has three results to tell apart: a request that succeeds, a request that times out because a policy dropped the packets, and a request that is refused because nothing listens on the port.

<!-- astrona:playground:destroy -->
