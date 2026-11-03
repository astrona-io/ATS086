---
draft: true
exam_objectives:
- Securing Traffic with Network Policies
---
# DNS And FQDN Policies

Pods often call services outside the cluster by name, such as a payment provider. The address behind a name changes, so an address list goes out of date. Cilium solves this by learning addresses from DNS answers. This part shows how to allow egress to a DNS name and why the DNS rule itself is needed.

## How `toFQDNs` works

A `toFQDNs` rule names a destination by DNS name. For this to work, Cilium must see the DNS answers. The DNS proxy in the Cilium agent reads the answers that the pod receives. It stores each name with its addresses and the time to live (TTL) of the answer, and allows egress to those addresses only. When the TTL ends, the address is forgotten unless a new answer renews it.

Because of this design, a policy with `toFQDNs` always has two egress rules: one to the DNS service that sends queries through the proxy, and one to the name.

## A policy for one name

Save this as `ciliumnetworkpolicy-shuttle-fqdn.yaml`. It lets `shuttle` resolve names and connect to `example.com` on port 443:

```yaml
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: shuttle-fqdn
  namespace: starfleet
spec:
  endpointSelector:
    matchLabels:
      app: shuttle
  egress:
  - toEndpoints:
    - matchLabels:
        k8s:io.kubernetes.pod.namespace: kube-system
        k8s:k8s-app: kube-dns
    toPorts:
    - ports:
      - port: "53"
        protocol: ANY
      rules:
        dns:
        - matchPattern: "*"
  - toFQDNs:
    - matchName: example.com
    toPorts:
    - ports:
      - port: "443"
        protocol: TCP
```

The first rule allows DNS queries for every name, and the `rules.dns` section sends them through the DNS proxy. The second rule allows connections to the addresses that belong to `example.com`.

<!-- astrona:playground:renew -->

Apply it. The test needs internet access from the cluster, so it works only if the playground has outbound access.

```sh
kubectl apply -f ciliumnetworkpolicy-shuttle-fqdn.yaml
kubectl -n starfleet exec shuttle -- curl -s -m 8 -o /dev/null -w '%{http_code}\n' https://example.com
kubectl -n starfleet exec shuttle -- curl -s -m 8 -o /dev/null -w '%{http_code}\n' https://example.org
```

The first request succeeds with an HTTP status. The second request times out, because the name `example.org` is not allowed even though the DNS query for it works. The DNS rule allows lookups for all names, and the address rule allows connections to one name.

## Patterns and the cache

`matchName` matches one exact name. `matchPattern` accepts the wildcard `*`: `*.example.com` matches one label below the domain, and `**.example.com` matches several labels. To see what Cilium learned, read the FQDN cache on the agent of the node where `shuttle` runs.

```sh
kubectl -n kube-system exec ds/cilium -c cilium-agent -- cilium-dbg fqdn cache list
```

The output lists names, the addresses learned and the expiry time. An empty list means that the DNS proxy did not see any answer, so check the DNS rule.

## In-cluster names

`toFQDNs` is meant for names outside the cluster. For cluster Services, select the backend pods with `toEndpoints`, or the Service with `toServices`.

## What you know now

A `toFQDNs` rule allows the addresses that DNS returned for a name. It needs a DNS rule that sends the queries through the Cilium DNS proxy. The FQDN cache shows the learned addresses. Names inside the cluster use endpoint rules.

## Common pitfalls

> [!WARNING]
> - **Writing `toFQDNs` without the DNS rule.** Cilium never learns the addresses, and the connection fails.
> - **Allowing only one name in the DNS rule and then using a CDN.** The related names must resolve too.
> - **Using `toFQDNs` for cluster Services.** Select the pods or the Service.
