# CiliumNetworkPolicy Structure

A standard NetworkPolicy works the same on every network plugin. A CiliumNetworkPolicy works only on Cilium, and in return it can express more. Before you use the extra features, learn how its basic structure maps to the standard one, because the same ideas appear under other field names.

## The same policy in two forms

A NetworkPolicy that lets `shuttle` reach `probe` on port 9898 has a `podSelector` for `probe` and an ingress rule with a `podSelector` for `shuttle`. In Cilium, the same intent looks like this.

Save this as `ciliumnetworkpolicy-probe-from-shuttle.yaml`:

```yaml
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: probe-from-shuttle
  namespace: starfleet
spec:
  endpointSelector:
    matchLabels:
      app: probe
  ingress:
  - fromEndpoints:
    - matchLabels:
        app: shuttle
    toPorts:
    - ports:
      - port: "9898"
        protocol: TCP
```

Apply it and test both clients:

```sh
kubectl apply -f ciliumnetworkpolicy-probe-from-shuttle.yaml
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
kubectl -n outpost exec drifter -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

The first request prints `200`. The second prints `000` after five seconds, and curl ends with exit code 28, a timeout. The result is the same as with a NetworkPolicy. The Cilium agent enforces both kinds, and the allow rules of all policies that select a pod add up.

## Field mapping

| NetworkPolicy | CiliumNetworkPolicy |
| --- | --- |
| `podSelector` | `endpointSelector` |
| `ingress[].from[].podSelector` | `ingress[].fromEndpoints[]` |
| `egress[].to[].podSelector` | `egress[].toEndpoints[]` |
| `ingress[].ports[]` | `ingress[].toPorts[].ports[]` |
| `policyTypes` | not used: an `ingress` or `egress` section decides |
| empty `podSelector` | empty `endpointSelector` (`{}`) selects every pod in the namespace |

Write ports as strings (`"9898"`). In a `toPorts` entry, `to` means the destination port of the connection, also in an ingress rule.

## When a Cilium policy isolates a pod

A pod is in default deny for ingress as soon as at least one policy selects it and has an `ingress` or `ingressDeny` section. The same holds for egress with `egress` or `egressDeny`. In default deny, the pod accepts only what an allow rule allows. A policy that selects a pod and has no section for a direction leaves that direction open.

To create a default deny with a CiliumNetworkPolicy, select every pod with `endpointSelector: {}` and give the policy an `ingress` list that holds one empty rule, written `- {}`. The section turns on default deny, and the empty rule allows no peer. Many teams keep the default deny as a standard NetworkPolicy, because that form is easier to read, and use Cilium policies for the extra features.

A policy can opt out of default deny. With `enableDefaultDeny: {ingress: false}` in its spec, the policy adds its rules without putting the selected pods into default deny for ingress. Teams use this for a policy that only adds a deny rule or a layer 7 rule on top of whatever other policies allow.

## Namespaces in labels

In a namespaced CiliumNetworkPolicy, `fromEndpoints` and `toEndpoints` select pods of the policy's own namespace, unless the selector names another namespace. Cilium gives every pod the label `io.kubernetes.pod.namespace`. Use it to select pods of another namespace:

```yaml
fromEndpoints:
- matchLabels:
    k8s:io.kubernetes.pod.namespace: outpost
    app: drifter
```

The prefix `k8s:` tells Cilium that the label comes from Kubernetes. You may leave it out. Without the namespace label, a rule never matches pods of another namespace.

## Inspect Cilium policies

The short name of the resource is `cnp`:

```sh
kubectl -n starfleet get cnp
kubectl -n starfleet describe cnp probe-from-shuttle
```

The API server checks the object against the schema of the custom resource and rejects a bad field name at once. The Cilium agent reads the accepted policy, and the status of the object shows whether the agents could use it. Delete the policy before you go on:

```sh
kubectl delete -f ciliumnetworkpolicy-probe-from-shuttle.yaml
```

## What you know now

A CiliumNetworkPolicy uses `endpointSelector`, `fromEndpoints`, `toEndpoints` and `toPorts`. The same agent enforces it next to the standard NetworkPolicy, and the allow rules of all policies add up. A section for a direction puts the selected pods into default deny for that direction. Selecting pods of another namespace needs the namespace label.

## Common pitfalls

> [!WARNING]
> - **Writing the port as a number.** Write `"9898"`, a string.
> - **Leaving out the namespace label for a peer in another namespace.** The rule then matches nothing.
> - **Expecting Cilium policies to replace NetworkPolicies.** Both are active at the same time.
