---
draft: true
exam_objectives:
- Securing Traffic with Network Policies
---
# Summary

An allow rule has two parts: a peer and, optionally, a port. The peer says who is on the other end of the connection. The port says which destination port and protocol the rule covers. If a part is missing, it matches everything, so a rule that is too short is open.

## What you learned

There are three peer types. A `podSelector` without a `namespaceSelector` matches pods in the namespace of the policy. A `namespaceSelector` matches every pod in the namespaces with the given labels, and Kubernetes labels each namespace with `kubernetes.io/metadata.name`, so a namespace can be selected by name. An `ipBlock` matches an address range and is meant for peers outside the cluster.

Selectors in one list item combine with AND, and separate list items combine with OR. This difference is only a dash in the YAML, and it decides whether a policy allows one pod or a whole namespace.

Ports are matched by number and protocol, by a range with `endPort`, or by a container port name. An egress policy protects the sender and lists the allowed destinations. A pod with closed egress also needs a rule for the cluster DNS service on UDP and TCP port 53, or name lookups fail. Cilium translates a Service address to a backend pod address before it applies policy, so rules name pods and not Services.

- AND is one list item with two selectors. OR is two list items.
- An empty selector matches everything in its scope.
- Egress rules need an explicit DNS allowance.
- The API has no deny rule, no HTTP matching, no DNS name matching and no logging.

Common namespace patterns repeat: a default deny policy, an allow rule for DNS, and allow rules that name the namespace and the labels of each caller. A multi-tier application needs one policy per tier, each listing only its direct callers, so a compromised front end cannot reach the database.

<!-- astrona:playground:destroy -->
