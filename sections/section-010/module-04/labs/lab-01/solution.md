# Find And Fix A Broken NetworkPolicy: Solution

Connect to the cluster first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-lab-010-04-01)"
```

## Step 1: Reproduce the failure

```sh
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

The request times out and prints 000. A timeout means a drop, not a refusal.

## Step 2: Read the objects

Check that the Service has an endpoint, then read the policies and the pod labels.

```sh
kubectl -n starfleet get endpoints probe
kubectl -n starfleet get pods --show-labels
kubectl -n starfleet get networkpolicy allow-shuttle-to-probe -o yaml
```

The Service has an endpoint, so the server is ready. The pod `shuttle` has the label `app: shuttle`, but the `from` entry in the policy names another label, and the port is 8080 instead of 9898.

## Step 3: Apply the corrected policy

Save this as `allow-shuttle-to-probe.yaml`:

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
kubectl apply -f allow-shuttle-to-probe.yaml
```

## Step 4: Check both clients

```sh
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
kubectl -n outpost exec drifter -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

The first command must print 200. The second must print 000.

Submit with `astrona submit -c sections/section-010/module-04/labs/lab-01`, then remove the environment with `astrona destroy ats-086-lab-010-04-01`.

## Common pitfalls

> [!WARNING]
> Fixing only one fault leaves the request failing and hides the second fault. Change the label and the port, then repeat the same request.
