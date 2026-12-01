# Isolate A Namespace With Default Deny: Solution

Connect to the cluster first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-lab-010-01-01)"
```

## Step 1: Check the starting state

Before any policy exists, both clients reach the server.

```sh
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
kubectl -n outpost exec drifter -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

## Step 2: Write the default deny policy

An empty `podSelector` selects every pod in the namespace. Listing `Ingress` in `policyTypes` without an `ingress` field isolates the pods and allows nothing. Save this as `default-deny-ingress.yaml`:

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
kubectl apply -f default-deny-ingress.yaml
```

## Step 3: Write the allow policy

The top-level `podSelector` selects the server pods. The `from` entry names the allowed client. Save this as `allow-shuttle-to-probe.yaml`:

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

The first command must print 200. The second must print 000 after the timeout. Submit with `astrona submit -c sections/section-010/module-10/labs/lab-01`, then remove the environment with `astrona destroy ats-086-lab-010-01-01`.

## Common pitfalls

> [!WARNING]
> A timeout does not name the failing layer. If the request from `shuttle` fails after both policies exist, check that the label on the `shuttle` pod is `app: shuttle` and that the Service has endpoints.
