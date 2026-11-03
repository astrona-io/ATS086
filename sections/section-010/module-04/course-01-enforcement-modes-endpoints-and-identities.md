---
draft: true
exam_objectives:
- Securing Traffic with Network Policies
---
# Enforcement Modes, Endpoints And Identities

To find out why a connection fails, you must know what the Cilium agent holds for each pod. It holds an endpoint, an identity and a policy state. This part shows how to read them, because every later check starts from this state.

## Enforcement modes

The Cilium agent has a setting called the policy enforcement mode. It has three values.

- `default` isolates a pod for a direction only when a policy selects it. This matches the Kubernetes behaviour and is the default.
- `always` isolates every pod in both directions, even when no policy selects it. Traffic is then denied unless a policy allows it.
- `never` disables policy enforcement. Policies are accepted and ignored.

The mode is the Helm value `policyEnforcementMode`. In the `always` mode a new pod without a policy cannot send or receive traffic, which is useful in a strict cluster and a surprise in a test cluster.

## Endpoints

Cilium creates an endpoint for every pod that it manages. The endpoint holds the labels, the identity and the policy state of the pod. The list is on the agent of the node where the pod runs.

<!-- astrona:playground:renew -->

```sh
kubectl -n kube-system exec ds/cilium -c cilium-agent -- cilium-dbg endpoint list
```

Each row is one endpoint. The columns show the endpoint number, the state of ingress and egress policy enforcement (`Disabled` or `Enabled`), the identity number, the labels and the IP address. A pod with `Disabled` in the ingress column has no ingress policy, so it accepts all traffic.

The same data is available through the Kubernetes API as CiliumEndpoint objects.

```sh
kubectl -n starfleet get ciliumendpoints
```

## Identities

Cilium does not compare IP addresses in policy rules. It gives each distinct set of labels one numeric identity, and the datapath compares identities. Pods with the same labels share an identity. When the labels of a pod change, the identity changes.

```sh
kubectl get ciliumidentities
```

The list shows each identity number and the labels behind it. The identity of `shuttle` includes the label `k8s:app=shuttle` and the namespace label. A policy that selects `app: shuttle` therefore matches the identity that holds this label.

## Policy state of an endpoint

Apply a default deny policy and read the endpoint list again. Save this as `default-deny-ingress.yaml`:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny-ingress
  namespace: starfleet
spec:
  podSelector: {}
  policyTypes:
  - Ingress
```

```sh
kubectl apply -f default-deny-ingress.yaml
kubectl -n kube-system exec ds/cilium -c cilium-agent -- cilium-dbg endpoint list
```

The ingress column now shows `Enabled` for the pods in `starfleet` on that node. This is the fastest way to confirm that a policy selects a pod. If the column stays `Disabled`, the selector matches nothing on that node, and the label or the namespace is the first thing to check.

## What you know now

The enforcement mode decides which pods are isolated without a policy. Every pod has an endpoint with an identity and a policy state per direction. Rules compare identities that come from labels. The endpoint list proves whether a policy selects a pod.

## Common pitfalls

> [!WARNING]
> - **Reading the endpoint list of the wrong node.** Each agent lists only its own endpoints.
> - **Forgetting that `always` mode isolates pods without policies.** New pods then lose all traffic.
> - **Assuming labels are shared across namespaces.** The namespace is part of the identity.
