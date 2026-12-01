# Port Ranges, Named Ports And IP Exceptions

Most rules name one port and one group of pods. Three fields cover the cases where that is not enough: `endPort` for a range of ports, a port name instead of a number, and `except` inside an `ipBlock`. Each has rules that the API server checks and rules that only the network plugin decides. This page writes one egress policy that uses all three.

## A range of ports with endPort

A `ports` entry with `endPort` matches every port from `port` to `endPort`, both included. The field has four rules:

- `port` must be set, because `endPort` without a start has no meaning;
- both `port` and `endPort` must be numbers, so a range cannot start at a port name;
- `endPort` must be equal to or greater than `port`;
- the network plugin must support `endPort`. A plugin that does not support it applies the rule to the single `port` only, without an error.

Cilium supports `endPort`. This entry matches TCP 9797, 9898 and every port in between:

```yaml
ports:
- protocol: TCP
  port: 9797
  endPort: 9898
```

## A port by name

A port can be the name of a container port. The plugin looks up the name on each pod at the destination of the connection. In an egress rule, those are the peer pods in `to`. Each pod can map the same name to a different number, and a pod that does not define the name does not match. The `probe` pods name TCP 9898 `http`, so `port: http` to the `probe` pods allows 9898 and nothing else.

A named port cannot start a range, and it is not the name of a Service port. It is the `name` in the `ports` list of the container.

## Addresses with holes in them

An `ipBlock` takes one `cidr` and an optional `except` list. Every `except` range must lie inside the `cidr`. The API server rejects a policy where it does not. The rule `0.0.0.0/0` with exceptions is a common way to say "the outside world, but not these ranges".

Two exceptions are worth knowing. The pod and Service ranges of the cluster are private addresses. In the playground, pods use `10.244.0.0/16`. Excluding `10.0.0.0/8` keeps the outside-world rule from also allowing pods and Services on plugins that match pod addresses with an `ipBlock`. The address `169.254.169.254` is the metadata service of many cloud providers, which can hand out credentials. A pod that only needs HTTPS on the internet has no reason to reach it.

## One policy with all three

This policy closes the egress of `shuttle` and then allows four things: DNS, the range 9797 to 9898 on `ledger`, the named port `http` on `probe`, and HTTPS to any address outside the two exceptions.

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
  - to:
    - podSelector:
        matchLabels:
          app: ledger
    ports:
    - protocol: TCP
      port: 9797
      endPort: 9898
  - to:
    - podSelector:
        matchLabels:
          app: probe
    ports:
    - protocol: TCP
      port: http
  - to:
    - ipBlock:
        cidr: 0.0.0.0/0
        except:
        - 10.0.0.0/8
        - 169.254.169.254/32
    ports:
    - protocol: TCP
      port: 443
```

Apply it:

```sh
kubectl apply -f shuttle-egress.yaml
```

The Services publish only port 9898, so test the other ports on the pod addresses. Store them first:

```sh
LEDGER_IP=$(kubectl -n starfleet get pod -l app=ledger -o jsonpath='{.items[0].status.podIP}')
PROBE_IP=$(kubectl -n starfleet get pod -l app=probe -o jsonpath='{.items[0].status.podIP}')
```

Then send one request to each port:

```sh
kubectl -n starfleet exec shuttle -- curl -s -m 3 -o /dev/null -w '%{http_code}\n' http://$LEDGER_IP:9797/metrics
kubectl -n starfleet exec shuttle -- curl -s -m 3 -o /dev/null -w '%{http_code}\n' http://$LEDGER_IP:9898/healthz
kubectl -n starfleet exec shuttle -- curl -s -m 3 -o /dev/null -w '%{http_code}\n' http://$LEDGER_IP:9999/
kubectl -n starfleet exec shuttle -- curl -s -m 3 -o /dev/null -w '%{http_code}\n' http://$PROBE_IP:9898/healthz
kubectl -n starfleet exec shuttle -- curl -s -m 3 -o /dev/null -w '%{http_code}\n' http://$PROBE_IP:9797/metrics
```

The first, second and fourth requests print `200`. The third prints `000`, because 9999 is outside the range. The fifth prints `000`, because the name `http` means 9898 on `probe`, and 9797 is a different name. A request by Service name, such as `http://probe.starfleet:9898/healthz`, also works, because the DNS rule lets the name resolve.

The HTTPS rule matters only for addresses outside the cluster, so check it by reading the policy back:

```sh
kubectl -n starfleet describe networkpolicy shuttle-egress
```

The output lists `0.0.0.0/0` with the two exceptions under `To`. Leave the policy in place or delete it with `kubectl -n starfleet delete networkpolicy shuttle-egress`.

## What you know now

`endPort` turns one numeric port into an inclusive range, and a plugin without range support quietly uses only the first port. A named port is looked up on the destination pods. An `ipBlock` with `except` removes ranges that lie inside its `cidr`, and the private pod ranges and the cloud metadata address are the usual ones to remove.

## Common pitfalls

> [!WARNING]
> Do not combine `endPort` with a port name. The range needs a number at both ends.
>
> Do not assume a plugin supports `endPort` because the API server accepted the policy. Without support, only the first port is allowed.
>
> Do not confuse a named port with a Service port name. The name comes from the container ports of the destination pods.
>
> Do not leave out the private ranges in an outside-world `ipBlock`. On some plugins, the rule then also allows pods and Services.
