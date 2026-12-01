# Allow One Workload Identity: Solution

Connect to the cluster first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-lab-040-02-01)"
```

## Step 1: Check the starting state

```sh
kubectl -n starfleet get peerauthentication
kubectl -n starfleet get pods --show-labels
kubectl -n starfleet exec scout -c client -- curl -s -m 8 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

Strict mode is on, the pod `probe` has the label `app=probe` and `scout` can still call it.

## Step 2: Write the policy

The identity of `shuttle` is `cluster.local/ns/starfleet/sa/shuttle`. Save this as `probe-allow-shuttle.yaml`:

```yaml
apiVersion: security.istio.io/v1
kind: AuthorizationPolicy
metadata:
  name: probe-allow-shuttle
  namespace: starfleet
spec:
  selector:
    matchLabels:
      app: probe
  action: ALLOW
  rules:
  - from:
    - source:
        principals:
        - cluster.local/ns/starfleet/sa/shuttle
```

Apply it:

```sh
kubectl apply -f probe-allow-shuttle.yaml
```

## Step 3: Check both clients

Wait a few seconds for the sidecars to receive the rule, then run:

```sh
kubectl -n starfleet exec shuttle -c client -- curl -s -m 8 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
kubectl -n starfleet exec scout -c client -- curl -s -m 8 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

The first request prints 200 and the second prints 403. Submit with `astrona submit -c sections/section-040/module-20/labs/lab-01`, then remove the environment with `astrona destroy ats-086-lab-040-02-01`.

## Common pitfalls

> [!WARNING]
> A wrong service account name in the principal denies every caller, including `shuttle`, because no rule matches.
