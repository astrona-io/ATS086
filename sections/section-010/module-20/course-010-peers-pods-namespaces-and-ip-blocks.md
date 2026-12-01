# Peers: Pods, Namespaces And IP Blocks

Every allow rule answers one question: who is on the other end of the connection? The NetworkPolicy API gives three ways to answer it. A wrong answer is hard to see in the YAML, because the three ways look alike and differ in small details of indentation. This page explains each peer type and then the one structure that decides how they combine.

## Pods in the same namespace

A `podSelector` in a `from` or `to` entry selects pods by label. When the entry has no `namespaceSelector`, the selector matches pods in the namespace of the policy. A policy in the playground can use this form: `shuttle` and `probe` share the namespace `starfleet`, so a `podSelector` for `app: shuttle` is enough.

The selector uses the same label syntax as a Deployment. `matchLabels` requires equality. `matchExpressions` supports the operators `In`, `NotIn`, `Exists` and `DoesNotExist`. This peer matches pods labelled `app: shuttle` or `app: scout`:

```yaml
- podSelector:
    matchExpressions:
    - key: app
      operator: In
      values: ["shuttle", "scout"]
```

An empty `podSelector: {}` matches every pod of the policy namespace.

## Pods in other namespaces

A `namespaceSelector` selects namespaces by their labels, and the entry then matches all pods in those namespaces. To allow `drifter` in the namespace `outpost`, use the automatic label:

```yaml
- namespaceSelector:
    matchLabels:
      kubernetes.io/metadata.name: outpost
```

This allows every pod in `outpost`, not only `drifter`. A new pod in that namespace gets the access at once. If you need only one pod from that namespace, combine both selectors as shown below.

A NetworkPolicy has no field that takes a namespace name. The label `kubernetes.io/metadata.name` is the way to name one. The control plane sets it on every namespace and users cannot change it, so it is safer than a label that anyone with the right to patch namespaces can copy. To allow several namespaces in one peer, use `matchExpressions` with `In`:

```yaml
- namespaceSelector:
    matchExpressions:
    - key: kubernetes.io/metadata.name
      operator: In
      values: ["outpost", "monitoring"]
```

The same form with `NotIn` matches every namespace except the listed ones. An empty `namespaceSelector: {}` matches every namespace of the cluster.

## One entry or two entries

This detail changes the meaning of a policy. In a `from` list, each item that starts with a dash is one peer. A single item can hold both `namespaceSelector` and `podSelector`. The two selectors in one item are joined by AND. Two items are joined by OR.

Compare these two rules. The first has one item with two selectors:

```yaml
ingress:
- from:
  - namespaceSelector:
      matchLabels:
        kubernetes.io/metadata.name: outpost
    podSelector:
      matchLabels:
        app: drifter
```

It allows pods with the label `app: drifter` that live in the namespace `outpost`. The second rule has two items:

```yaml
ingress:
- from:
  - namespaceSelector:
      matchLabels:
        kubernetes.io/metadata.name: outpost
  - podSelector:
      matchLabels:
        app: drifter
```

It allows every pod in `outpost`, and also every pod with the label `app: drifter` in the namespace of the policy. The only difference is a dash and two spaces. Always read the dashes: a dash starts a new peer.

![Diagram: one from item with a namespaceSelector and a podSelector matches app=drifter pods in outpost only; two items match every pod in outpost plus app=drifter pods in the policy namespace](images/peer-one-item-or-two.svg)

When you are not sure how a policy was read, run `kubectl describe networkpolicy`. It prints each peer on its own line, so an AND peer shows as one line with both selectors, and an OR peer as two lines.

## Save and apply a combined rule

This policy protects `probe` and allows only `drifter` from `outpost`.

Save this as `probe-from-outpost-drifter.yaml`:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: probe-from-outpost-drifter
  namespace: starfleet
spec:
  podSelector:
    matchLabels:
      app: probe
  policyTypes:
  - Ingress
  ingress:
  - from:
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: outpost
      podSelector:
        matchLabels:
          app: drifter
```

Apply it:

```sh
kubectl apply -f probe-from-outpost-drifter.yaml
```

Because this policy selects `probe` for ingress, `probe` now accepts only `drifter`. The request from `shuttle` times out, and the request from `drifter` returns `200`. Test both to see the effect:

```sh
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
kubectl -n outpost exec drifter -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

Now change the file so that the two selectors are two items, apply it again and repeat the checks. `drifter` still passes. The difference appears only when a second pod exists in `outpost` with another label: with the AND form it is blocked, with the OR form it is allowed.

## IP blocks

An `ipBlock` selects an address range. Use it for peers that are not pods, such as a database on a virtual machine or an external service. It has a `cidr` and an optional `except` list of ranges. Each `except` range must lie inside the `cidr`, and the API server rejects a policy where it does not. This peer matches `172.18.0.0/16` without `172.18.5.0/24`:

```yaml
- ipBlock:
    cidr: 172.18.0.0/16
    except:
    - 172.18.5.0/24
```

Pod addresses are not stable, so do not use an `ipBlock` for traffic between pods. Cluster-external addresses are the intended use.

Traffic that enters or leaves the cluster often has its address rewritten on the way, for example by a load balancer, a Service of type `NodePort` or the address translation of a node. Kubernetes does not define whether that rewrite happens before or after the policy is checked. The answer differs between network plugins, cloud providers and Service implementations. An `ipBlock` for a client range may therefore see a node address instead of the client address. Test an `ipBlock` rule on the plugin you run.

## What you know now

You can select pods, namespaces and address ranges. You know that a namespace has an automatic label, that a selector in a rule without `namespaceSelector` is limited to the policy namespace, and that two selectors in one list item combine with AND while two list items combine with OR.

Peers answer who may connect. Rules also need a port, and egress rules bring a new problem: a pod that may send nothing cannot resolve a name. Ports and DNS rules complete the picture.

## Common pitfalls

> [!WARNING]
> Do not start a `podSelector` with a new dash when you mean one peer. The rule then allows far more pods.
>
> Do not use `namespaceSelector: {}` when you mean one namespace. The empty selector matches every namespace.
>
> Do not select a namespace by a label that no namespace carries. The policy is valid and allows nothing.
>
> Do not write an `except` range outside its `cidr`. The API server rejects the policy.
