# What A NetworkPolicy Selects And Allows

A cluster without policies has no firewall between pods. Before you can restrict anything, you need an exact picture of what a NetworkPolicy object is, which pods it affects and who carries out the restriction. This page gives that picture.

## A policy is data, not enforcement

A NetworkPolicy is an object stored in the Kubernetes API server. The API server validates it and saves it, and that is all it does. It never blocks a packet. The enforcement is done by the network plugin on each node. The plugin watches the policy objects, translates them into rules in the kernel of the node and drops traffic that no rule allows.

This split has a practical consequence. If the network plugin does not implement NetworkPolicy, the API server still accepts your policy, `kubectl get networkpolicy` still shows it, and no traffic is blocked. The object gives a false sense of safety. Always test the effect of a policy with a real request, as you do in this module.

In the playground, Cilium is the network plugin. The Cilium agent on each node watches the policies and compiles them into eBPF programs and maps that decide, for every packet, whether to forward or to drop it. The agent also stores per-pod information in `CiliumEndpoint` objects, so you can inspect what it did.

## The fields of a policy

A NetworkPolicy has a `metadata.namespace` and a `spec` with four fields that matter here.

- `podSelector` chooses the pods the policy applies to, among the pods of the same namespace. An empty selector (`{}`) chooses every pod in the namespace.
- `policyTypes` lists the directions that the policy controls: `Ingress`, `Egress` or both.
- `ingress` is a list of allow rules for traffic that arrives at the selected pods.
- `egress` is a list of allow rules for traffic that the selected pods send.

Each rule lists peers (`from` for ingress, `to` for egress) and `ports`. A peer is a `podSelector`, a `namespaceSelector` or an `ipBlock`. A connection matches a rule when its peer matches one of the peers and its port matches one of the ports. If a rule has no `ports`, all ports match. If a rule has no `from` or `to`, all peers match.

If you leave `policyTypes` out, Kubernetes fills it in for you. `Ingress` is always set, and `Egress` is set only when the policy has an `egress` field. So a policy with only egress rules and no `policyTypes` also isolates ingress, and its pods accept nothing. Write the list yourself, every time.

The first policy selects the `probe` pods and allows ingress only from pods labelled `app: shuttle` in the same namespace, on TCP port 9898.

Save this as `probe-from-shuttle.yaml`:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: probe-from-shuttle
  namespace: starfleet
spec:
  podSelector:
    matchLabels:
      app: probe
  policyTypes:
  - Ingress
  ingress:
  - from:
    - podSelector:
        matchLabels:
          app: shuttle
    ports:
    - protocol: TCP
      port: 9898
```

Apply it:

```sh
kubectl apply -f probe-from-shuttle.yaml
```

Read the YAML from top to bottom. The `podSelector` at the top of the `spec` answers the question "which pods does this policy protect?" The `from` entry answers "who may connect?" The `ports` entry answers "to which port?" These three answers are separate, and mixing them up is the most common authoring mistake.

## Isolation: what changes when a policy selects a pod

A pod has two separate kinds of isolation: one for egress and one for ingress. Before any policy exists, a pod is non-isolated in both directions. It accepts connections from anywhere and it can connect anywhere. The moment one policy selects the pod, the pod becomes isolated in each direction that the policy lists in `policyTypes`.

For an isolated direction, the pod accepts only the connections that the allow rules of all selecting policies permit. Everything else is dropped. The pod is still open in the other direction. A policy with `policyTypes: [Ingress]` isolates ingress only, so the pod can still send traffic anywhere.

Run the two checks again after you apply `probe-from-shuttle.yaml`. The request from `shuttle` still returns `200`. The request from `drifter` now fails: the client waits until the five-second limit expires and `curl` prints `000` as the status code, because no HTTP response arrived. The packet was dropped, not rejected, so the client sees a timeout and not an immediate error.

```sh
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
kubectl -n outpost exec drifter -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

## Both ends must allow a connection

A connection from one pod to another passes two checks. If the source pod is isolated for egress, one of its egress rules must allow the connection. If the destination pod is isolated for ingress, one of its ingress rules must allow it. A pod that is not isolated in a direction skips that check.

![Diagram: a connection from shuttle passes an egress check at the source and an ingress check at the destination before it reaches probe; replies pass without a rule](images/both-ends-must-allow.svg)

In the playground, `shuttle` is not isolated for egress, so only the ingress rule on `probe` matters. Once a namespace isolates its clients for egress too, an ingress rule on the server is no longer enough, and you need an egress rule on the client as well.

## Policies only add

Several policies can select the same pod. The pod accepts a connection if at least one policy allows it. The allowed set is the union of all the rules. The evaluation order of the policies does not matter. A NetworkPolicy has no `deny` rule, so a second policy can never take away something that a first policy allowed. To remove access, you must delete or change the policy that grants it.

This rule is why default deny works. A policy with an empty `podSelector` and no rules isolates every pod and allows nothing. All the narrow allow policies that you add later open one path at a time.

## Replies are allowed automatically

Network policy rules describe the direction in which a connection starts. If `shuttle` is allowed to connect to `probe`, the response packets of that same connection travel back without needing an egress rule on `probe` or an ingress rule on `shuttle`. Cilium tracks each connection and allows the packets that belong to an established one. A new connection that `probe` started towards `shuttle` would be a separate connection, and the rules would apply to it.

## Which traffic policies never touch

A NetworkPolicy matches pods, namespaces and IP ranges. It does not match HTTP paths, HTTP methods or user identities. It works on layers 3 and 4 of the network stack: addresses and ports. The `protocol` of a port is `TCP` (the default), `UDP` or `SCTP`. Every plugin that supports NetworkPolicy handles TCP and UDP, and SCTP works only when the plugin supports it. The API does not say what happens to other protocols such as ICMP, so `ping` can pass a policy on one plugin and fail on another. Test with the protocol your application really uses.

Policies also do not apply to traffic between two containers of the same pod, because those containers share one network namespace and use the loopback interface.

Traffic from the node to the pods on that node is allowed, so the kubelet can keep running its health probes. The API does not let you write a rule that blocks it.

## What you know now

A NetworkPolicy is a stored description. The network plugin enforces it. The `podSelector` chooses the protected pods, `policyTypes` chooses the isolated directions, and the rules add allowed connections. A pod that no policy selects stays open, both ends of a connection must allow it, and no rule can subtract access.

The open question is how to make a whole namespace closed by default, so that new pods are protected before anyone writes a rule for them. Default deny policies answer it.

## Common pitfalls

> [!WARNING]
> Do not leave out `policyTypes`. Kubernetes always adds `Ingress`, so an egress-only policy without the list also closes ingress.
>
> Do not test only from an allowed pod. A request from a pod that the policy allows always passes, so test from an allowed and from a blocked client.
>
> Do not look for a deny rule. If something is allowed that should not be, look at the other policies that select the same pod.
>
> Do not trust a policy because the API server accepted it. A plugin without policy support stores the object and enforces nothing.
