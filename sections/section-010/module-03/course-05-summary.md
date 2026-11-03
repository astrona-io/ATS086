---
draft: true
exam_objectives:
- Securing Traffic with Network Policies
---
# Summary

Cilium enforces the standard NetworkPolicy and adds two policy kinds of its own: the namespaced CiliumNetworkPolicy and the cluster-wide CiliumClusterwideNetworkPolicy. They use the field `endpointSelector` to choose pods and `fromEndpoints`, `toEndpoints`, `toEntities`, `toCIDR` and `toFQDNs` to name peers. Policies of all kinds add up, and a pod is isolated for a direction when a policy selects it with a rule section for that direction.

Entities name peers that labels cannot, such as the node, the API server and the world. Deny rules win over allow rules and do not isolate a pod by themselves. Cluster-wide policies apply to all namespaces.

A layer 7 rule sends traffic through Envoy and allows requests by method, path, host and header. A denied request gets HTTP `403` at once, while a source that no rule names gets a timeout. FQDN rules allow the addresses that DNS returns for a name, and they need a DNS rule so the Cilium DNS proxy sees the answers.

- The field for selecting pods is `endpointSelector`.
- Ports are strings.
- Deny rules win.
- An HTTP `403` means a layer 7 rule, and a timeout means layer 3 or 4.
- `toFQDNs` needs a DNS rule.

<!-- astrona:playground:destroy -->
