# Allow One HTTP Path With CiliumNetworkPolicy: Solution

Connect to the cluster first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-lab-010-03-01)"
```

## Step 1: Check the starting state

Before any policy exists, both clients reach every path.

```sh
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/version
kubectl -n outpost exec drifter -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

## Step 2: Write the policy

`endpointSelector` selects the server pods. `fromEndpoints` names the allowed client. The `toPorts` entry limits the port, and its `rules.http` list limits the method and path. Save this as `ciliumnetworkpolicy-probe-l7.yaml`:

```yaml
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: probe-l7
  namespace: starfleet
spec:
  endpointSelector:
    matchLabels:
      app: probe
  ingress:
  - fromEndpoints:
    - matchLabels:
        app: shuttle
    toPorts:
    - ports:
      - port: "9898"
        protocol: TCP
      rules:
        http:
        - method: GET
          path: /healthz
```

Apply it:

```sh
kubectl apply -f ciliumnetworkpolicy-probe-l7.yaml
```

## Step 3: Check the result

```sh
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/version
kubectl -n outpost exec drifter -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

The first command must print 200 and the second must print 403, because Cilium answers a denied path at layer 7. The third must not print 200: it times out and prints 000, because the layer 4 rule drops the connection.

Submit with `astrona submit -c sections/section-010/module-30/labs/lab-01`, then remove the environment with `astrona destroy ats-086-lab-010-03-01`.

## Common pitfalls

> [!WARNING]
> A 403 comes from the layer 7 rule and a timeout comes from the layer 4 rule. If `shuttle` also gets 403 on `/healthz`, check that the path in the rule is exactly `/healthz` and that the method is `GET`.
