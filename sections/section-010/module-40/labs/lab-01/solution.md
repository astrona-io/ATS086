# Find And Fix A Broken NetworkPolicy — Solution

You solve this lab by reading the evidence first and then changing one policy. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: look at the starting state

Reproduce the failure and read the exit code of curl:

```sh
kubectl -n starfleet-086-010-04-01 exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-010-04-01:9898/healthz
echo $?
```

The command prints `000`, and the exit code is 28, a timeout. A timeout points to a dropped packet, not to a failed name lookup (exit code 6) or a refused connection (exit code 7). Check that the Service has a ready backend, then read the policies and the pod labels:

```sh
kubectl -n starfleet-086-010-04-01 get endpointslices -l kubernetes.io/service-name=probe
kubectl -n starfleet-086-010-04-01 get networkpolicy
kubectl -n starfleet-086-010-04-01 get networkpolicy allow-shuttle-to-probe -o yaml
kubectl -n starfleet-086-010-04-01 get pods --show-labels
```

## Step 2: read the dropped flow in Hubble

An ingress drop is recorded by the Cilium agent on the node of the destination pod. Find that node and its agent, then ask Hubble for dropped flows to the `probe` pods:

```sh
NODE=$(kubectl -n starfleet-086-010-04-01 get pod -l app=probe -o jsonpath='{.items[0].spec.nodeName}')
AGENT=$(kubectl -n kube-system get pod -l k8s-app=cilium --field-selector spec.nodeName=$NODE -o jsonpath='{.items[0].metadata.name}')
kubectl -n kube-system exec $AGENT -c cilium-agent -- hubble observe --verdict DROPPED --to-pod starfleet-086-010-04-01/probe --last 10
```

Each line shows the source `starfleet-086-010-04-01/shuttle`, the destination `probe` pod on port 9898 and the verdict `DROPPED`. The Hubble UI tab shows the same flows for the namespace `starfleet-086-010-04-01`, drawn as a map. The flow names port 9898, while the policy allows port 8080, and the policy asks for the label `app: shuttel`, while the pod has `app: shuttle`. These are the two faults.

## Step 3: fix the selector and the port (check `allow-policy-fixed`)

Save this as `networkpolicy-allow-shuttle-to-probe.yaml`:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-shuttle-to-probe
  namespace: starfleet-086-010-04-01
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
```

The `from` entry has only a `podSelector`, so it matches pods in `starfleet-086-010-04-01` only. That keeps `drifter` out.

## Step 4: test the allowed client (check `shuttle-reaches-probe`)

```sh
kubectl -n starfleet-086-010-04-01 exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-010-04-01:9898/healthz
kubectl -n kube-system exec $AGENT -c cilium-agent -- hubble observe --verdict FORWARDED --from-pod starfleet-086-010-04-01/shuttle --last 5
```

The request prints `200`, and Hubble now records the flows from `shuttle` as `FORWARDED`.

## Step 5: test the blocked client (check `drifter-blocked`)

```sh
kubectl -n outpost-086-010-04-01 exec drifter -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-010-04-01:9898/healthz
```

The command prints `000` after five seconds, with exit code 28.

## Step 6: keep the default deny (check `default-deny-kept`)

```sh
kubectl -n starfleet-086-010-04-01 get networkpolicy
```

The list still shows `default-deny-ingress` and `allow-shuttle-to-probe`, and nothing else.

## Step 7: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> Do not fix only one fault. With the label fixed and the port still 8080, or the other way round, `shuttle` still times out.
>
> Do not delete `default-deny-ingress` to make the request pass. Then every pod reaches `probe` and `drifter` is no longer blocked.
>
> Do not add a `namespaceSelector: {}` next to the `podSelector`. It matches pods with the label in every namespace.
>
> Do not run `hubble observe` on the agent of the client's node and stop there. The ingress drop is recorded on the node of the `probe` pod.
