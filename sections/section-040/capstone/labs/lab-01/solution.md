# Workload Identity Capstone: Solution

Connect to the cluster first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-lab-040-cap)"
```

## Step 1: Plan the two layers

Mutual TLS gives every caller a verified identity and refuses callers without a sidecar. The authorization policy then decides what each identity may do. The rule must combine the principal and the method inside one rule, because fields in one rule are combined with AND.

## Step 2: Write the objects

Save this as `lockdown.yaml`:

```yaml
apiVersion: security.istio.io/v1
kind: PeerAuthentication
metadata:
  name: default
  namespace: starfleet
spec:
  mtls:
    mode: STRICT
---
apiVersion: security.istio.io/v1
kind: AuthorizationPolicy
metadata:
  name: probe-read-only-shuttle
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
    to:
    - operation:
        methods:
        - GET
```

Apply it:

```sh
kubectl apply -f lockdown.yaml
```

## Step 3: Test every caller

Wait a few seconds for the sidecars to receive the rules, then run:

```sh
kubectl -n starfleet exec shuttle -c client -- curl -s -m 8 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
kubectl -n starfleet exec shuttle -c client -- curl -s -m 8 -o /dev/null -w '%{http_code}\n' -X POST -d x http://probe.starfleet:9898/healthz
kubectl -n starfleet exec scout -c client -- curl -s -m 8 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
kubectl -n outpost exec drifter -c client -- curl -s -m 8 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

The results are 200, 403, 403 and 000. Submit with `astrona submit -c sections/section-040/capstone/labs/lab-01`, then remove the environment with `astrona destroy ats-086-lab-040-cap`.

## Common pitfalls

> [!WARNING]
> Putting the principal and the method in two separate rules allows every method for `shuttle` and `GET` for every caller. Keep them in one rule.
