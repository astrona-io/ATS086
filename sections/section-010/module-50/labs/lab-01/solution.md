# Use Port Ranges, Named Ports And IP Exceptions — Solution

You solve this lab with one egress NetworkPolicy that has four rules. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: look at the starting state

```sh
kubectl -n starfleet-086-010-05-01 get pods -o wide --show-labels
kubectl -n starfleet-086-010-05-01 get pod -l app=probe -o jsonpath='{.items[0].spec.containers[0].ports}'
```

The second command prints the three named container ports. Note the pod IPs: the metrics and gRPC ports are not published by the Services, so you test them by pod IP.

## Step 2: write the egress policy (all five checks)

Each rule does one job:

- The DNS rule allows port 53 over UDP and TCP to CoreDNS only.
- The `ledger` rule uses `port: 9797` with `endPort: 9898`. The range includes both ends. `endPort` needs a numeric `port`, and it must not be smaller than `port`.
- The `probe` rule names the port `http`. A named port is looked up on the destination pod, so it means 9898 on `probe`.
- The `ipBlock` rule allows HTTPS to the internet. The `except` list removes `10.0.0.0/8`, which holds the pod and Service networks, and `169.254.169.254/32`, the cloud metadata address.

Save this as `networkpolicy-shuttle-egress.yaml`:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: shuttle-egress
  namespace: starfleet-086-010-05-01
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
kubectl apply -f networkpolicy-shuttle-egress.yaml
```

## Step 3: test the ports

Replace `LEDGER_IP` and `PROBE_IP` with the pod IPs from step 1:

```sh
kubectl -n starfleet-086-010-05-01 exec shuttle -- curl -s -m 3 -o /dev/null -w '%{http_code}\n' http://LEDGER_IP:9797/metrics
kubectl -n starfleet-086-010-05-01 exec shuttle -- curl -s -m 3 -o /dev/null -w '%{http_code}\n' http://LEDGER_IP:9999/
kubectl -n starfleet-086-010-05-01 exec shuttle -- curl -s -m 3 -o /dev/null -w '%{http_code}\n' http://PROBE_IP:9898/healthz
kubectl -n starfleet-086-010-05-01 exec shuttle -- curl -s -m 3 -o /dev/null -w '%{http_code}\n' http://PROBE_IP:9797/metrics
```

The first and third commands print `200`. The second and fourth print `000` after three seconds and exit with code 28, a timeout.

## Step 4: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> Do not use a named port with `endPort`. A range needs numbers on both ends.
>
> Do not expect every network plugin to honour `endPort`. A plugin without support applies only the single `port`; Cilium supports ranges.
>
> Do not leave `10.0.0.0/8` out of the `except` list. Without it, the `0.0.0.0/0` rule may also allow TCP 443 to pods and Services.
>
> Do not put the `ipBlock` and a `podSelector` in the same rule unless you mean OR. Each item of `to` is a separate peer.
