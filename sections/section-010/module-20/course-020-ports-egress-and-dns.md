# Ports, Egress And DNS

A rule with a peer and no ports allows every port. A narrow policy limits the port as well. Egress adds one more subject: a pod that may send traffic only to certain peers must also be allowed to ask the cluster DNS service for the address of those peers. This page covers the port fields and builds a complete egress policy.

## Ports

Each rule can carry a `ports` list. A connection matches when its destination port and protocol match one entry. The protocol is `TCP` by default, and `UDP` and `SCTP` are also valid. A rule for SCTP works only when the network plugin supports SCTP.

```yaml
ports:
- protocol: TCP
  port: 9898
```

A port can also be a name. The name refers to a `containerPort` name on the pods at the destination of the connection. In an ingress rule, those are the pods that the policy selects. In an egress rule, they are the peer pods in `to`. The plugin looks up the number on each destination pod, so the policy keeps working when the number changes:

```yaml
ports:
- protocol: TCP
  port: http
```

The `probe` pods in the playground name their container port `http`, and the `probe` Service sends its traffic to that name. A named port that no destination pod defines matches nothing.

A rule can also cover a range of ports with the field `endPort`, which has rules of its own.

## Egress rules

An egress policy selects the pods that send the traffic, and its rules describe the destinations. The field is `to` instead of `from`. For ports, the rule describes the destination port on the peer.

Think of the policy as protecting the sender. The `podSelector` at the top picks the client, and each `to` entry picks a server. Compare this with ingress, where the top `podSelector` picks the server and each `from` entry picks a client.

## Why DNS must be allowed

The pod `shuttle` calls the address `http://probe.starfleet:9898`. Before it can open the connection, it must resolve the name. The resolver in the pod sends a request on UDP port 53 to the cluster DNS service, which is implemented by CoreDNS pods in the namespace `kube-system`. DNS falls back to TCP port 53 for large responses.

When egress is closed for `shuttle`, this request is dropped too. The application then reports a name resolution failure. The error text does not mention a policy, so the cause is easy to miss. Allow DNS in every egress policy that restricts a pod.

The CoreDNS pods carry the label `k8s-app: kube-dns`. Select them with both a namespace selector and a pod selector in one item, so that only the DNS pods of `kube-system` match.

![Diagram: shuttle is isolated for egress; rule one allows UDP and TCP 53 to kube-dns in kube-system, rule two allows TCP 9898 to probe, and the request to ledger matches no rule and is dropped](images/egress-needs-dns.svg)

## A complete egress policy

This policy isolates the egress of `shuttle`, allows the `probe` pods on TCP 9898 and allows DNS.

Save this as `shuttle-egress.yaml`:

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

The standard API has clear limits. It matches addresses and ports, not HTTP paths, methods or headers. It has no explicit deny rule and no rule order, because rules only allow. It cannot match a DNS name such as `api.example.com`, and it cannot log a dropped packet. Keep these limits in mind when a requirement sounds like one of them: the answer is then not a NetworkPolicy.

## What you know now

You can limit a rule by port number or by a named port. You can write an egress policy that names the allowed destinations, and you know that DNS needs its own rule on UDP and TCP port 53. You can also say which requirements the standard API cannot meet.

## Common pitfalls

> [!WARNING]
> Do not forget TCP port 53. Large DNS responses and some resolvers use it.
>
> Do not allow the DNS namespace without the DNS pods, or the other way around. The combined item is more precise.
>
> Do not put a rule in the policy of the client when it belongs to the server, or the reverse. Decide which pods the policy protects first.
>
> Do not expect a missing rule to mean "allowed". Anything not listed in an isolated direction is dropped.
