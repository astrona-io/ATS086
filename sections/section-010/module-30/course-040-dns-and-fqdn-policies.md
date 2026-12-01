# DNS And FQDN Policies

Pods often call services outside the cluster by name, such as a payment provider. The addresses behind a name change, so a list of addresses goes out of date. Cilium solves this by learning the addresses from the DNS answers that the pod receives. This page shows how to allow egress to a DNS name and why the policy needs a DNS rule as well.

## How `toFQDNs` works

A `toFQDNs` rule names a destination by DNS name. The addresses come from a DNS proxy inside the Cilium agent:

1. A `rules.dns` section on the rule that allows DNS sends every DNS query of the pod through the DNS proxy.
2. The proxy forwards the query to CoreDNS and reads the answer. It allows only the names that the `rules.dns` list permits.
3. The agent stores each name with its addresses and the time to live (TTL) of the answer, and the `toFQDNs` rule allows egress to those addresses.
4. When the TTL ends, the addresses are forgotten unless a new answer renews them.

Because of this design, a policy with `toFQDNs` always has two egress rules: one to the DNS server with `rules.dns`, and one to the name. Without the `rules.dns` section, DNS still works, but the proxy never sees the answers, so Cilium learns no address and the `toFQDNs` rule allows nothing.

## A policy for one name

This policy lets `shuttle` resolve every name and connect to `example.com` on port 443. Save it as `ciliumnetworkpolicy-shuttle-fqdn.yaml`:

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

The first rule selects the CoreDNS pods by their namespace and `k8s-app` labels, allows port 53 over UDP and TCP (`protocol: ANY`) and permits queries for every name. The second rule allows connections to the addresses of `example.com`. A `toFQDNs` rule cannot hold other peer fields such as `toEndpoints` in the same rule.

Apply it. The connection test needs internet access from the cluster, so it works only when the playground has outbound access:

```sh
kubectl apply -f ciliumnetworkpolicy-shuttle-fqdn.yaml
kubectl -n starfleet exec shuttle -- curl -s -m 8 -o /dev/null -w '%{http_code}\n' https://example.com/
kubectl -n starfleet exec shuttle -- curl -s -m 8 -o /dev/null -w '%{http_code}\n' https://example.org/
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

The first request gets an HTTP status. The second times out: the DNS rule allows the lookup of `example.org`, but no rule allows a connection to its addresses. The third times out as well, because the policy allows no traffic to `probe`.

## Patterns and the cache

`matchName` matches one exact name. `matchPattern` accepts the wildcard `*`: `*.example.com` matches every name directly below `example.com`, and `*` alone matches every name. Use the same fields in `rules.dns` to limit which names a pod may look up.

The cache lives in the Cilium agent on the node of the pod. Find that agent, then list what the DNS proxy learned:

```sh
NODE=$(kubectl -n starfleet get pod shuttle -o jsonpath='{.spec.nodeName}')
AGENT=$(kubectl -n kube-system get pod -l k8s-app=cilium --field-selector spec.nodeName=$NODE -o jsonpath='{.items[0].metadata.name}')
kubectl -n kube-system exec $AGENT -c cilium-agent -- cilium-dbg fqdn cache list
```

The output lists the names, the learned addresses and when they expire. An empty list means that the DNS proxy saw no answer, so check the `rules.dns` section.

## Names inside the cluster

`toFQDNs` is meant for names outside the cluster. For cluster Services, select the backend pods with `toEndpoints`, or the Service with `toServices`. The policy still needs the DNS rule so the pod can resolve the Service name.

Delete the policy when you finish:

```sh
kubectl delete -f ciliumnetworkpolicy-shuttle-fqdn.yaml
```

## What you know now

A `toFQDNs` rule allows the addresses that DNS returned for a name. It needs a DNS rule with `rules.dns`, which sends the queries through the Cilium DNS proxy. The FQDN cache in the agent on the pod's node shows the learned addresses. Names inside the cluster use endpoint or Service rules.

## Common pitfalls

> [!WARNING]
> - **Writing `toFQDNs` without `rules.dns`.** Cilium never learns the addresses, and the connection fails.
> - **Allowing only one name in the DNS rule for a site that redirects to others.** Every name the client looks up must be allowed.
> - **Using `toFQDNs` for cluster Services.** Select the pods or the Service.
> - **Reading the FQDN cache in a random agent.** Each agent knows only the pods on its own node.
