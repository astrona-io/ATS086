# Pod Lifecycle, Host Network And Existing Connections

The rules of NetworkPolicy are exact about which connections a policy allows. They are less exact about when a policy takes effect and which traffic it can see. This page covers three such cases. In each one, Kubernetes leaves part of the answer to the network plugin, so a design must not depend on one plugin's choice.

## A policy takes effect eventually

The API server stores a new policy at once, and the network plugin applies it a little later. Kubernetes gives no API that tells you when the plugin has finished. Two cases follow from that delay.

If a pod starts before the plugin has handled a new policy that selects it, the pod can run unprotected for a moment. The isolation applies as soon as the plugin catches up. Once the plugin has handled a policy, every new pod that the policy selects is isolated before any of its containers start. The isolation covers init containers, sidecar containers and regular containers alike, because a policy applies to the whole pod.

The plugin may also apply isolation before the matching allow rules. In the worst case, a new pod starts with no network access at all for a short time. An application must therefore tolerate a network that is not yet what it expects. When a pod must reach a destination before it can start, add an init container that waits until the destination answers. The kubelet starts the application containers only after the init container ends.

## Pods on the host network

A pod with `hostNetwork: true` uses the network namespace of its node. It has the address of the node, not an address from the pod range. Kubernetes does not define how NetworkPolicy treats such a pod. It allows one of two behaviours:

- the plugin tells the traffic of a host network pod apart from all other traffic of the node, and applies policies to it like to any other pod;
- the plugin cannot tell it apart, so it ignores host network pods when it matches `podSelector` and `namespaceSelector`, and treats their traffic like any other traffic of the node address.

The second behaviour is the most common one. It applies both when a host network pod is the subject of a policy and when it is a peer in a rule. With that behaviour, a `podSelector` peer cannot allow traffic from a host network pod, and an `ipBlock` that contains the node address may allow it instead. Find out what your plugin does before you write rules for host network pods, and test them.

## Existing connections

A policy change can affect a connection that is already open. The change can come from a new or edited policy, or from a new label on a pod or a namespace that a policy selects. Kubernetes leaves it to the plugin whether the change applies to the open connection. A policy that denies a connection that was allowed before may close it, or may let it run until it ends.

Try it in the playground. podinfo answers `/delay/20` after twenty seconds, which gives you time to change the policy while the request is open.

Save this as `ledger-deny-ingress.yaml`:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: ledger-deny-ingress
  namespace: starfleet
spec:
  podSelector:
    matchLabels:
      app: ledger
  policyTypes:
  - Ingress
```

Start the slow request in the background, then apply the policy while it runs:

```sh
kubectl -n outpost exec drifter -- curl -s -m 30 -o /dev/null -w '%{http_code}\n' http://ledger.starfleet:9898/delay/20 &
kubectl apply -f ledger-deny-ingress.yaml
wait
```

Write down whether the request printed `200` or `000`. Then send a new request:

```sh
kubectl -n outpost exec drifter -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://ledger.starfleet:9898/healthz
```

The new request must time out, because the policy now isolates `ledger`. The result of the slow request belongs to this plugin, at this version. Do not build on it. Apply policy changes before traffic starts, or restart the clients after a change that must cut existing connections.

Delete the policy before you move on:

```sh
kubectl -n starfleet delete networkpolicy ledger-deny-ingress
```

## What you know now

A policy applies eventually, not at once, and a new pod may start before its rules are in place, so pods must cope with a delayed network. Host network pods share the address of their node, and most plugins cannot select them by label. Whether a policy change reaches a connection that is already open is up to the plugin.

## Common pitfalls

> [!WARNING]
> Do not rely on a policy being active when a pod starts. Use an init container that waits for the destinations the pod needs.
>
> Do not select host network pods with a `podSelector` and trust the result. On most plugins, their traffic is node traffic.
>
> Do not expect a new deny to cut a running connection. Test new connections, and restart clients when a running one must end.
