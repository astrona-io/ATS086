# Summary

An allow rule has two parts: a peer and, optionally, a port. The peer says who is on the other end of the connection. The port says which destination port and protocol the rule covers. If a part is missing, it matches everything, so a rule that is too short is open.

There are three peer types. A `podSelector` without a `namespaceSelector` matches pods in the namespace of the policy. A `namespaceSelector` matches every pod in the namespaces with the given labels. A policy cannot list namespace names directly, but every namespace carries the label `kubernetes.io/metadata.name`, so `matchLabels` selects one namespace by name and `matchExpressions` with `In` selects several. An `ipBlock` matches an address range, with optional `except` ranges inside it, and is meant for peers outside the cluster. Whether it sees the original address of a client behind a load balancer or a Service is not defined, and depends on the plugin.

Selectors in one list item combine with AND, and separate list items combine with OR. This difference is only a dash in the YAML, and it decides whether a policy allows one pod or a whole namespace.

Ports are matched by number and protocol, or by the name of a container port on the destination pods. An egress policy protects the sender and lists the allowed destinations. A pod with closed egress also needs a rule for the cluster DNS service on UDP and TCP port 53, or name lookups fail. Cilium translates a Service address to a backend pod address before it applies policy, so rules name pods and not Services.

Common namespace patterns repeat: same namespace only, one shared namespace on one port, DNS egress and narrow egress to each real destination. A multi-tier application needs a table of flows, one small policy per flow, allow policies before the default deny, and a test matrix before and after.

Key facts to remember:

- AND is one list item with two selectors. OR is two list items.
- An empty selector matches everything in its scope; `namespaceSelector: {}` matches every namespace.
- `kubernetes.io/metadata.name` selects a namespace by name; `In` with a list selects several.
- A named port is the name of a container port on the pods at the destination.
- Egress rules need an explicit DNS allowance on UDP and TCP 53.
- With both directions isolated, a flow needs an egress rule at the client and an ingress rule at the server.

<!-- astrona:playground:destroy -->
