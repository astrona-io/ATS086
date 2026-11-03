---
draft: true
exam_objectives:
- Securing Traffic with Network Policies
---
# CiliumNetworkPolicy Structure

The standard NetworkPolicy is the same on every network plugin. A CiliumNetworkPolicy is not: it works only on Cilium, and in return it can express more. Before you use the extra features, you need to know how the basic structure maps to the standard one, because the same ideas appear under different field names.

## The same policy in two forms

The standard policy from earlier lets `shuttle` reach `probe` on port 9898. In Cilium, the same intent looks like this. Save it as `ciliumnetworkpolicy-probe-from-shuttle.yaml`:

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

<!-- astrona:playground:renew -->

Apply it and test both clients.

```sh
kubectl apply -f ciliumnetworkpolicy-probe-from-shuttle.yaml
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
kubectl -n outpost exec drifter -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

The first request prints `200`, and the second prints `000` after the time limit. The result is the same as with a NetworkPolicy. The Cilium agent enforces both kinds, and the policies from both kinds add up.

## Field mapping

| NetworkPolicy | CiliumNetworkPolicy |
| --- | --- |
| `podSelector` | `endpointSelector` |
| `ingress[].from[].podSelector` | `ingress[].fromEndpoints[].matchLabels` |
| `ingress[].ports[]` | `ingress[].toPorts[].ports[]` |
| `policyTypes` | not needed, the presence of `ingress` or `egress` decides |
| empty `podSelector` | empty `endpointSelector` (`{}`) selects all |

Ports are strings in Cilium (`"9898"`). In a `toPorts` entry the word `to` names the destination port of the connection, also for ingress rules.

## When a Cilium policy isolates a pod

A pod is isolated for ingress when at least one policy selects it and has an `ingress` or `ingressDeny` section. The same applies to egress. A policy that selects a pod and has no `ingress` section leaves ingress open. To create a default deny with a CiliumNetworkPolicy, give the policy an `endpointSelector: {}` and an `ingress` list that holds one empty rule, written `- {}`. The Cilium documentation uses this form: the section turns on ingress isolation, and the empty rule does not allow any peer. Because this form is easy to misread, many teams keep the default deny as a standard NetworkPolicy and use Cilium policies for the extra features.

## Namespaces in labels

Inside a namespaced CiliumNetworkPolicy, `fromEndpoints` selects pods of the same namespace unless the selector names another namespace. To select pods of another namespace, use the label `k8s:io.kubernetes.pod.namespace`:

```yaml
fromEndpoints:
- matchLabels:
    k8s:io.kubernetes.pod.namespace: outpost
    app: drifter
```

The prefix `k8s:` tells Cilium that the label comes from Kubernetes. Without the namespace label, a rule never matches pods in other namespaces.

## Inspecting Cilium policies

The short name of the resource is `cnp`.

```sh
kubectl -n starfleet get cnp
kubectl -n starfleet describe cnp probe-from-shuttle
```

The `describe` output prints the status of the policy. Because Cilium validates the object when it loads it, a policy with a bad field shows an error in the status, and a policy that the API server rejects never reaches the agent.

## What you know now

A CiliumNetworkPolicy uses `endpointSelector`, `fromEndpoints` and `toPorts`. It is enforced by the same agent as the standard NetworkPolicy, and both kinds add up. Selecting pods of another namespace needs the namespace label.

## Common pitfalls

> [!WARNING]
> - **Writing the port as a number.** Cilium expects a string.
> - **Omitting the namespace label for a peer in another namespace.** The rule then matches nothing.
> - **Assuming that Cilium policies replace NetworkPolicies.** Both are active at the same time.
