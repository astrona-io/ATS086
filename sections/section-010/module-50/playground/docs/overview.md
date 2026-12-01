---
exam_objectives:
- Securing Traffic with Network Policies
---
# Playground Guide: Port Ranges, Named Ports And IP Exceptions

Work in a shell on your own computer. `kubectl`, the Kubernetes command-line tool, normally already points at the playground cluster after the playground starts. A kubeconfig is the file that tells `kubectl` which cluster to use and which credentials to send. To be sure that you work on the playground and not on another cluster, select the playground's kubeconfig and check the context:

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-playground-010-05)"
test "$(kubectl config current-context)" = "kind-astro-ats-086-playground-010-05" || exit 1
```

The `test` line stops the shell when the context belongs to another cluster. Keep this shell open while you work through the pages of the module.

## Look at the starting state

This playground is a two-node `kind` cluster with Cilium 1.21.0-pre.4, which enforces NetworkPolicy and supports `endPort`. The `starfleet` namespace runs the `probe` and `ledger` pods and the `shuttle` client pod. The `outpost` namespace runs the `drifter` client pod. The podinfo containers name their ports `http` (TCP 9898), `http-metrics` (TCP 9797) and `grpc` (TCP 9999). The Services publish port 9898 only, so you reach the other ports by pod IP.

```sh
kubectl -n starfleet get pods -o wide --show-labels
kubectl -n starfleet get pod -l app=ledger -o jsonpath='{.items[0].spec.containers[0].ports}'
```

Keep the pod IPs at hand. In the commands below, replace `LEDGER_IP` and `PROBE_IP` with them.

## Allow a port range and a named port

Save this as `networkpolicy-shuttle-egress.yaml`:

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

## Check the result

```sh
kubectl -n starfleet exec shuttle -- curl -s -m 3 -o /dev/null -w '%{http_code}\n' http://LEDGER_IP:9797/metrics
kubectl -n starfleet exec shuttle -- curl -s -m 3 -o /dev/null -w '%{http_code}\n' http://LEDGER_IP:9898/healthz
kubectl -n starfleet exec shuttle -- curl -s -m 3 -o /dev/null -w '%{http_code}\n' http://LEDGER_IP:9999/
kubectl -n starfleet exec shuttle -- curl -s -m 3 -o /dev/null -w '%{http_code}\n' http://PROBE_IP:9898/healthz
kubectl -n starfleet exec shuttle -- curl -s -m 3 -o /dev/null -w '%{http_code}\n' http://PROBE_IP:9797/metrics
```

The first, second and fourth commands print `200`. The third and fifth print `000`: 9999 is outside the range, and the named port `http` means only 9898 on `probe`. A timeout means that Cilium dropped the packets: `curl` prints `000` and exits with code 28. An error such as a missing pod, a failed name lookup or a refused connection does not prove that a policy works.

The policy has no DNS rule, so requests by Service name fail. That is on purpose here: it keeps the test to pod IPs. Add an egress rule for the cluster DNS service on UDP and TCP port 53 when you want names to work.

## Look at existing connections

Save this as `networkpolicy-ledger-deny-ingress.yaml`:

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

Start a request from `drifter` that takes 20 seconds, because podinfo waits before it answers `/delay/20`. While it runs, apply the policy:

```sh
kubectl -n outpost exec drifter -- curl -s -m 30 -o /dev/null -w '%{http_code}\n' http://ledger.starfleet:9898/delay/20 &
kubectl apply -f networkpolicy-ledger-deny-ingress.yaml
wait
```

Whether the running request finishes is up to the network plugin. Kubernetes leaves the effect of a policy change on existing connections undefined, so write down what you see instead of relying on it.

## Common pitfalls

> [!WARNING]
> `endPort` needs a numeric `port`, and a network plugin without range support applies only the single `port`. A named port is looked up on each destination pod, so the same name can mean different numbers on different pods. Leave `10.0.0.0/8` in the `except` list, or the `0.0.0.0/0` rule may also allow traffic to pods and Services.
