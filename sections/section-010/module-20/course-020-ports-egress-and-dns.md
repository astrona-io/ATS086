---
draft: true
exam_objectives:
- Securing Traffic with Network Policies
---
# Ports, Egress And DNS

A rule with a peer and no ports allows every port. A narrow policy limits the port as well. Egress adds one more subject: a pod that may send traffic only to certain peers must also be allowed to ask the cluster DNS service for the address of those peers. This part covers the port fields and builds a complete egress policy.

## Ports

Each rule can carry a `ports` list. A connection matches when its destination port and protocol match one entry. The protocol is `TCP` by default, and `UDP` and `SCTP` are also valid.

```yaml
ports:
- protocol: TCP
  port: 9898
```

A range of ports uses the field `endPort`. The range includes both ends, and `endPort` must not be smaller than `port`.

```yaml
ports:
- protocol: TCP
  port: 32000
  endPort: 32768
```

A port can also be a name. The name refers to a `containerPort` name in the pods that the rule selects. The policy then keeps working when the number changes. Named ports are valid only where the selected pods define them, so they suit ingress rules, where the policy selects the destination pods.

## Egress rules

An egress policy selects the pods that send the traffic, and its rules describe the destinations. The field is `to` instead of `from`. For ports, the rule describes the destination port on the peer.

Think of the policy as protecting the sender. The `podSelector` at the top picks the client, and each `to` entry picks a server. Compare this with ingress, where the top `podSelector` picks the server and each `from` entry picks a client.

## Why DNS must be allowed

The pod `shuttle` calls the address `http://probe.starfleet:9898`. Before it can open the connection, it must resolve the name. The resolver in the pod sends a request on UDP port 53 to the cluster DNS service, which is implemented by CoreDNS pods in the namespace `kube-system`. DNS falls back to TCP port 53 for large responses.

When egress is closed for `shuttle`, this request is dropped too. The application then reports a name resolution failure. The error text does not mention a policy, so the cause is easy to miss. Allow DNS in every egress policy that restricts a pod.

The CoreDNS pods carry the label `k8s-app: kube-dns`. Select them with both a namespace selector and a pod selector in one item, so that only the DNS pods of `kube-system` match.

## A complete egress policy

Save this as `shuttle-egress.yaml`. It isolates the egress of `shuttle`, allows the `probe` pods on TCP 9898 and allows DNS:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: shuttle-egress
  namespace: starfleet
spec:
  podSelector:
    matchLabels:
      app: shuttle
  policyTypes:
  - Egress
  egress:
  - to:
    - podSelector:
        matchLabels:
          app: probe
    ports:
    - protocol: TCP
      port: 9898
  - to:
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: kube-system
      podSelector:
        matchLabels:
          k8s-app: kube-dns
    ports:
    - protocol: UDP
      port: 53
    - protocol: TCP
      port: 53
```

Apply it:

```sh
kubectl apply -f shuttle-egress.yaml
```

Now test the three behaviours. The request to `probe` must succeed, the request to `ledger` must fail although both Services exist, and the request to `ledger` shows that name resolution still works.

```sh
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://ledger.starfleet:9898/healthz
```

The first command prints `200`. The second prints `000` after the timeout, because the destination `ledger` matches no egress rule. The name `ledger.starfleet` still resolved, because the DNS rule allows it. To see what happens without the DNS rule, delete the second item of the policy and run the first command again: the request fails before any connection to `probe` is attempted, because the name does not resolve.

## Service addresses and policy

A pod sends its request to the cluster IP of a Service. Cilium translates the Service address to a pod address before it applies the policy, so the rule must name the backend pods, not the Service. A policy that allows a `ipBlock` for the Service cluster IP does not behave as you may expect on every plugin, so select the backend pods by label.

## What a NetworkPolicy cannot do

The standard API has clear limits, and exam questions often test them:

- It cannot match HTTP paths, methods or headers, only addresses and ports.
- It cannot write an explicit deny rule or a rule order. Rules only allow.
- It cannot select a node as a peer or select traffic to the node itself in a general way.
- It cannot match a DNS name, such as `api.example.com`. Name-based rules need a plugin extension.
- It cannot log a dropped packet. Logging is a feature of the plugin.

## What you know now

You can limit a rule by port, by a range or by a named port. You can write an egress policy that names the allowed destinations, and you know that DNS needs its own rule on UDP and TCP port 53. You can also say which requirements the standard API cannot meet.

## Common pitfalls

- Forgetting TCP port 53. Large DNS responses and some resolvers use it.
- Allowing the DNS namespace but not the pods, or the other way around. The combined item is more precise.
- Using a policy on the client for a rule that belongs to the server, and the reverse. Decide which pods the policy protects first.
- Expecting a rule for `ledger` to be created by the absence of a rule. Anything not listed in an isolated direction is dropped.
