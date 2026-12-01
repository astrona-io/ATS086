# Allow Egress By DNS Name And Entities — Solution

You solve this lab with one CiliumNetworkPolicy that has four egress rules. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: look at the starting state

Check the labels of the client and of the DNS pods, and that no policy exists yet:

```sh
kubectl -n starfleet-086-010-03-03 get pods --show-labels
kubectl -n kube-system get pods -l k8s-app=kube-dns --show-labels
kubectl get networkpolicy,ciliumnetworkpolicy -A
```

Without a policy, `shuttle` reaches the `probe` Service:

```sh
kubectl -n starfleet-086-010-03-03 exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-010-03-03.svc.cluster.local:9898/healthz
```

The command prints `200`.

## Step 2: allow DNS through the DNS proxy (check `dns-proxy-rule`)

As soon as a policy has an `egress` section for a pod, the pod may send only what a rule allows. Name lookups stop unless a rule allows DNS. The first rule selects the CoreDNS pods by their namespace and `k8s-app` labels and allows port 53 for both UDP and TCP (`protocol: ANY`).

The `rules.dns` list does two things. It sends every DNS query through the DNS proxy inside the Cilium agent, and it says which names the pod may ask for. `matchPattern: "*"` allows every name. The DNS proxy reads each answer, so Cilium learns which addresses belong to which name.

## Step 3: allow one name (check `fqdn-learned`)

A `toFQDNs` rule allows the addresses that DNS returned for a name. `matchName` matches one exact name. A `toFQDNs` rule cannot hold other selectors such as `toEndpoints`, but it may have `toPorts`, here TCP 443.

## Step 4: allow the API server (check `apiserver-allowed`)

The `kube-apiserver` entity names the Kubernetes API server, wherever it runs. Use the entity, not an address range: Cilium does not apply address rules to the addresses of nodes and pods that it manages.

## Step 5: allow the kubelet on the node (check `host-allowed`)

The `host` entity is the node on which the pod runs. The `toPorts` entry limits the rule to TCP 10250, the port of the kubelet.

Save the whole policy as `ciliumnetworkpolicy-shuttle-egress.yaml`:

```yaml
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: shuttle-egress
  namespace: starfleet-086-010-03-03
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
  - toEntities:
    - kube-apiserver
  - toEntities:
    - host
    toPorts:
    - ports:
      - port: "10250"
        protocol: TCP
```

Apply it:

```sh
kubectl apply -f ciliumnetworkpolicy-shuttle-egress.yaml
```

## Step 6: test each rule (checks `dns-proxy-rule` to `probe-blocked`)

First the name lookup and the connection to the `probe` Service:

```sh
kubectl -n starfleet-086-010-03-03 exec shuttle -- nslookup probe.starfleet-086-010-03-03.svc.cluster.local
kubectl -n starfleet-086-010-03-03 exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-010-03-03.svc.cluster.local:9898/healthz
```

The lookup prints the address of the Service. The request prints `000` and curl ends with exit code 28, a timeout: the name resolves, and Cilium drops the connection. Without the DNS rule, the lookup itself would fail first.

Next, make `shuttle` look up and connect to `example.com`, then read what the DNS proxy learned. The FQDN cache lives in the agent on the node of `shuttle`:

```sh
kubectl -n starfleet-086-010-03-03 exec shuttle -- curl -s -m 8 -o /dev/null -w '%{http_code}\n' https://example.com/
NODE=$(kubectl -n starfleet-086-010-03-03 get pod shuttle -o jsonpath='{.spec.nodeName}')
AGENT=$(kubectl -n kube-system get pod -l k8s-app=cilium --field-selector spec.nodeName=$NODE -o jsonpath='{.items[0].metadata.name}')
kubectl -n kube-system exec $AGENT -c cilium-agent -- cilium-dbg fqdn cache list
```

The cache lists `example.com` with the addresses that DNS returned. The request to `example.com` needs internet access from the cluster; the cache entry needs only the DNS answer.

Last, the API server and the kubelet. Any HTTP status, also `401` or `403`, proves that the connection was allowed:

```sh
API=$(kubectl -n default get endpointslices -l kubernetes.io/service-name=kubernetes -o jsonpath='{.items[0].endpoints[0].addresses[0]}')
HOST_IP=$(kubectl -n starfleet-086-010-03-03 get pod shuttle -o jsonpath='{.status.hostIP}')
kubectl -n starfleet-086-010-03-03 exec shuttle -- curl -sk -m 5 -o /dev/null -w '%{http_code}\n' https://$API:6443/version
kubectl -n starfleet-086-010-03-03 exec shuttle -- curl -sk -m 5 -o /dev/null -w '%{http_code}\n' https://$HOST_IP:10250/healthz
```

Neither command prints `000`.

## Step 7: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> Do not leave out `rules.dns`. Without it, DNS works but the DNS proxy never sees the answers, so Cilium learns no address for `example.com` and the `toFQDNs` rule allows nothing.
>
> Do not put `toEndpoints` or `toEntities` in the same rule as `toFQDNs`. Cilium rejects that rule.
>
> Do not allow `world`, `cluster` or `all` to make a test pass. Then `shuttle` reaches the `probe` Service and the last check fails.
>
> Do not leave out `toPorts` on the `host` rule. The task allows the kubelet port only.
