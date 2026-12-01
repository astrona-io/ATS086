---
exam_objectives:
- Securing Traffic with Network Policies
---
# Playground Guide: Deny By Default, Then Allow One Client

Work in a shell on your own computer. `kubectl`, the Kubernetes command-line tool, normally already points at the playground cluster after the playground starts. A kubeconfig is the file that tells `kubectl` which cluster to use and which credentials to send. To be sure that you work on the playground and not on another cluster, select the playground's kubeconfig and check the context:

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-playground-010-01)"
test "$(kubectl config current-context)" = "kind-astro-ats-086-playground-010-01" || exit 1
```

The `test` line stops the shell when the context belongs to another cluster. Keep this shell open while you work through the pages of the module.

## Look at the starting state

This playground is a two-node `kind` cluster with Cilium 1.21.0-pre.4, which enforces NetworkPolicy. The `starfleet` namespace runs the `probe` pod (podinfo on TCP 9898) behind the `probe` Service, and the `shuttle` client pod. The `outpost` namespace runs the `drifter` client pod. Both clients contain `curl`.

```sh
kubectl -n starfleet get pods --show-labels
kubectl -n outpost get pods --show-labels
kubectl get networkpolicy -A
```

No policy exists, so both clients reach `probe`:

```sh
kubectl -n starfleet exec shuttle -- curl -s -m 3 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
kubectl -n outpost exec drifter -- curl -s -m 3 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

## Deny all ingress

Save this as `networkpolicy-default-deny-ingress.yaml`:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny-ingress
  namespace: starfleet
spec:
  podSelector: {}
  policyTypes:
  - Ingress
```

Apply it:

```sh
kubectl apply -f networkpolicy-default-deny-ingress.yaml
```

Repeat both requests. Both now print `000` after three seconds.

## Allow one client

Save this as `networkpolicy-allow-shuttle-to-probe.yaml`:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-shuttle-to-probe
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
kubectl apply -f networkpolicy-allow-shuttle-to-probe.yaml
kubectl -n starfleet describe networkpolicy
```

## Check the result

```sh
kubectl -n starfleet exec shuttle -- curl -s -m 3 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
kubectl -n outpost exec drifter -- curl -s -m 3 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

The first command prints `200`. The second prints `000`. A timeout means that Cilium dropped the packets: `curl` prints `000` and exits with code 28. An error such as a missing pod, a failed name lookup or a refused connection does not prove that a policy works.

Delete the allow policy with `kubectl -n starfleet delete networkpolicy allow-shuttle-to-probe` and repeat the first request: the default deny stays in force.

## Common pitfalls

> [!WARNING]
> Policies add up; none of them can take away what another allows. Always test a client that must be blocked as well as one that must get through. Run the commands one by one: a blocked request exits with a nonzero status, so a script that stops on the first error stops there.
