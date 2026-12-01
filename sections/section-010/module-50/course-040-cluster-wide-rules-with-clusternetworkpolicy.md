# Cluster-Wide Rules With ClusterNetworkPolicy

A NetworkPolicy belongs to one namespace and is written by the team that owns it. A cluster administrator often needs rules that hold for every namespace, whatever the teams write: block the cloud metadata service everywhere, always let the monitoring system in, or deny traffic between two tenants. ClusterNetworkPolicy is the Kubernetes API for those rules.

ClusterNetworkPolicy is not part of Kubernetes itself. The Network Policy API working group of the Kubernetes project publishes it as a custom resource in the API group `policy.networking.k8s.io`, version `v1beta1`. The network plugin has to implement it. Cilium does not implement ClusterNetworkPolicy, so the playground cannot run the examples on this page. Read them as a design, and use CiliumClusterwideNetworkPolicy for cluster-wide rules on a Cilium cluster.

## From AdminNetworkPolicy to ClusterNetworkPolicy

Earlier versions of the same project had two resources: AdminNetworkPolicy for rules that override namespace policies, and BaselineAdminNetworkPolicy for defaults that namespace policies can override. ClusterNetworkPolicy merges both into one kind with a `tier` field. Some names changed on the way: the action `Allow` became `Accept`, and the `ports` of a rule became `protocols`. Material that still shows AdminNetworkPolicy or BaselineAdminNetworkPolicy describes the older API.

## Tiers and the order of evaluation

A connection is checked in three tiers, in this order:

1. the **Admin** tier of ClusterNetworkPolicy;
2. the **NetworkPolicy** tier, which holds the ordinary namespaced policies;
3. the **Baseline** tier of ClusterNetworkPolicy.

If nothing matched in any tier, the connection is allowed, as it is in a cluster without policies.

![Diagram: a connection goes to the Admin tier first, where Accept or Deny is final and Pass or no match moves on; the NetworkPolicy tier decides for every pod it selects; pods not selected move to the Baseline tier; with no match the connection is allowed](images/policy-tiers.svg)

Each rule has an `action`:

- `Accept` allows the connection and its replies, and stops the evaluation;
- `Deny` drops the connection and stops the evaluation;
- `Pass` skips the rest of the current tier and moves on to the next one.

In the Admin tier, `Pass` is how an administrator hands a decision back to the namespace teams. The NetworkPolicy tier always makes a final decision for the pods that a NetworkPolicy selects, so the Baseline tier only matters for pods that no NetworkPolicy selects.

Inside one tier, each policy has a `priority` from 0 to 1000. A lower number wins. If two policies in the same tier have the same priority and both match a connection, the result is not defined, so give each policy its own priority. Inside one policy, the rule written first has the highest precedence. A policy holds at most 25 ingress and 25 egress rules.

## The shape of a policy

A ClusterNetworkPolicy is not namespaced. Its `subject` selects the pods it applies to, either by namespace with `namespaces`, or by namespace and pod with `pods`. Ingress rules list peers in `from`, egress rules in `to`. A peer is `namespaces`, `pods`, or in egress rules also `networks`, a list of CIDR ranges. Ports sit under `protocols`, per protocol, as a single `number` or a `range` with `start` and `end`.

This Admin tier policy blocks the cloud metadata service for every pod in the cluster, whatever the namespace policies allow:

```yaml
apiVersion: policy.networking.k8s.io/v1beta1
kind: ClusterNetworkPolicy
metadata:
  name: deny-metadata-service
spec:
  tier: Admin
  priority: 10
  subject:
    namespaces: {}
  egress:
  - name: deny-metadata
    action: Deny
    to:
    - networks:
      - 169.254.169.254/32
```

This Admin tier policy always lets the `monitoring` namespace scrape TCP 9797, and passes all other traffic into `kube-system` on to the next tiers:

```yaml
apiVersion: policy.networking.k8s.io/v1beta1
kind: ClusterNetworkPolicy
metadata:
  name: monitoring-always-in
spec:
  tier: Admin
  priority: 20
  subject:
    namespaces: {}
  ingress:
  - name: accept-monitoring
    action: Accept
    from:
    - namespaces:
        matchLabels:
          kubernetes.io/metadata.name: monitoring
    protocols:
    - tcp:
        destinationPort:
          number: 9797
```

And this Baseline tier policy isolates the namespaces of one tenant by default. Pods in namespaces labelled `tenant: blue` accept connections from other `tenant: blue` namespaces and nothing else. A team that writes its own NetworkPolicy for a pod replaces this default for that pod:

```yaml
apiVersion: policy.networking.k8s.io/v1beta1
kind: ClusterNetworkPolicy
metadata:
  name: baseline-tenant-blue
spec:
  tier: Baseline
  priority: 100
  subject:
    namespaces:
      matchLabels:
        tenant: blue
  ingress:
  - name: accept-same-tenant
    action: Accept
    from:
    - namespaces:
        matchLabels:
          tenant: blue
  - name: deny-everything-else
    action: Deny
    from:
    - namespaces: {}
```

The rules run from top to bottom, and the first match decides. The `Accept` rule comes first, so the `Deny` rule catches only what the first rule did not accept. Swap the two rules and the tenant loses its own traffic too.

## When to use which

Use NetworkPolicy for the rules of one application, written by the team that owns it. Use the Admin tier for rules that no team may override, such as blocking the metadata service. Use the Baseline tier for defaults that teams may replace, such as a namespace isolation that applies until a team writes its own policy. On a Cilium cluster, CiliumClusterwideNetworkPolicy fills the same role, with its own deny rules instead of tiers.

## What you know now

ClusterNetworkPolicy is a cluster-scoped custom resource with an Admin tier above NetworkPolicy and a Baseline tier below it. `Accept` and `Deny` are final, `Pass` hands the decision to the next tier, and a lower priority number wins within a tier. It replaces AdminNetworkPolicy and BaselineAdminNetworkPolicy, and it needs a network plugin that implements it, which Cilium does not.

## Common pitfalls

> [!WARNING]
> Do not apply a ClusterNetworkPolicy to a cluster whose plugin does not implement it. The object is stored and nothing is enforced.
>
> Do not give two policies in the same tier the same priority. When both match, the result is not defined.
>
> Do not expect the Baseline tier to apply to a pod that a NetworkPolicy selects. For that pod, the NetworkPolicy decides.
>
> Do not copy AdminNetworkPolicy examples into a ClusterNetworkPolicy. The action names and the port fields changed.
