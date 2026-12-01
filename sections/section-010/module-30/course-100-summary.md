# Summary

Cilium enforces the standard NetworkPolicy and adds two policy kinds of its own: the namespaced CiliumNetworkPolicy and the CiliumClusterwideNetworkPolicy, which has no namespace. Both choose pods with `endpointSelector` and name peers with `fromEndpoints`, `toEndpoints`, `fromEntities`, `toEntities`, CIDR fields and `toFQDNs`. The allow rules of all policies that select a pod add up. A pod is in default deny for a direction as soon as a policy selects it with an allow or deny section for that direction.

Entities name peers that labels cannot: `world` for everything outside the cluster, `host` for the pod's own node, `remote-node` for the other nodes, `kube-apiserver` for the API server, `cluster` for all of these plus every pod, and `all` for everything. Deny rules in `ingressDeny` and `egressDeny` win over every allow rule, and a deny section puts the selected pods into default deny too, so add an allow rule for the traffic you keep. A clusterwide policy selects the namespace it protects with the label `io.kubernetes.pod.namespace`.

A `rules.http` section sends traffic through Envoy, which allows requests by method, path, host and header. A request that matches no entry gets HTTP `403` at once, while a source that no rule names times out. A `toFQDNs` rule allows the addresses that DNS returned for a name, and it needs a DNS rule with `rules.dns` so that the Cilium DNS proxy sees the answers.

Key facts to remember:

- Select pods with `endpointSelector`, and write ports as strings.
- A pod of another namespace needs the label `k8s:io.kubernetes.pod.namespace` in the selector.
- `cluster` includes `host`, `remote-node` and `kube-apiserver`; `world` is every address outside the cluster.
- A deny rule wins over every allow rule; deny rules cannot hold layer 7 rules or `toFQDNs`.
- HTTP `403` at once means a layer 7 denial; a timeout means a layer 3 or layer 4 drop.
- `toFQDNs` needs `rules.dns`; `cilium-dbg fqdn cache list` in the agent on the pod's node shows what was learned.

<!-- astrona:playground:destroy -->
