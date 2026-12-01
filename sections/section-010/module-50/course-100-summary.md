# Summary

A NetworkPolicy takes effect eventually. A pod can start before the plugin has handled a new policy, and isolation can arrive before the allow rules, so pods must cope with a network that is not ready yet, for example with an init container that waits for its destinations. A pod on the host network uses the address of its node, and most plugins cannot select it by label, so they treat its traffic as node traffic. Whether a policy change reaches a connection that is already open is up to the plugin.

`endPort` turns a numeric `port` into an inclusive range. It needs a numeric start, an end that is not smaller, and a plugin that supports it; without support, only the first port is allowed. A named port is the name of a container port, looked up on each destination pod. An `ipBlock` with `except` removes ranges that must lie inside its `cidr`, and the private cluster ranges and the cloud metadata address are the usual ones to remove.

NetworkPolicy cannot force a gateway, handle TLS, select nodes or Services by name, take third-party policy requests, set defaults for every namespace, answer reachability queries, log, deny explicitly or block loopback and node traffic. It also cannot match HTTP requests or DNS names. Cilium policies add deny, layer 7 and DNS rules and cluster-wide policies; a service mesh adds a common gateway, mutual TLS and workload identity; Hubble records flows and verdicts.

ClusterNetworkPolicy, from the Kubernetes Network Policy API project, adds an Admin tier above NetworkPolicy and a Baseline tier below it. It replaces AdminNetworkPolicy and BaselineAdminNetworkPolicy and needs a plugin that implements it; Cilium does not.

Key facts to remember:

- New pods can start before their policies apply; design for a delayed network.
- Host network pods behave like node traffic on most plugins.
- Existing connections may or may not survive a new policy.
- `endPort` needs a numeric `port` and plugin support.
- A named port resolves on the destination pods.
- `except` ranges must lie inside the `cidr`.
- ClusterNetworkPolicy order: Admin, then NetworkPolicy, then Baseline, then allow; `Accept` and `Deny` are final, `Pass` moves on.

<!-- astrona:playground:destroy -->
