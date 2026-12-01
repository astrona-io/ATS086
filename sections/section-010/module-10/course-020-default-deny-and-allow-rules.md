# Default Deny And Allow Rules

An unprotected namespace relies on every author to remember a policy for every new workload. A namespace with default deny reverses that: new pods start with no access, and each connection that must work is allowed on purpose. This page builds that pattern in three steps. It starts with the default deny policy, adds a narrow allow rule and then checks the result from the client side.

## The three default deny policies

A default deny policy is an ordinary NetworkPolicy with two properties: its `podSelector` is empty, so it selects every pod in its namespace, and it has no rules for the direction it isolates. A pod that the policy selects is isolated in that direction and nothing is allowed.

To deny all ingress, list `Ingress` in `policyTypes` and add no `ingress` field. Save this as `default-deny-ingress.yaml`:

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

To deny all egress, write the same policy with `Egress` in `policyTypes`. To deny both directions in one object, list both types. One object for both directions has the same effect as one policy per direction. Many teams keep one object per direction because each can be removed on its own.

This object isolates both directions:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny-all
  namespace: starfleet
spec:
  podSelector: {}
  policyTypes:
  - Ingress
  - Egress
```

Do not apply it to the playground yet, because the steps below use the ingress-only policy.

## Check what deny did

After `default-deny-ingress` exists, no pod in `starfleet` accepts a connection from any source. That includes `shuttle`, which could reach `probe` a moment ago. Run the two checks:

```sh
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
kubectl -n outpost exec drifter -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

Both commands now print `000`, because both requests time out. The policy selected the `probe` pods for ingress and allowed nothing. The `drifter` pod lives in the namespace `outpost`, which has no policy, so `drifter` itself is still free to send traffic. Only the destination side is closed.

## Open one path with an allow policy

Now add the one connection that must work. The allow rule is a separate policy so that you can remove it without touching the default deny. It protects the `probe` pods and permits `shuttle` on TCP port 9898. Save this as `allow-shuttle-to-probe.yaml`:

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

Then repeat the two checks.

The request from `shuttle` returns `200` again. The request from `drifter` still times out, for two reasons: `drifter` is in another namespace, and the `from` entry has a `podSelector` only. A `podSelector` without a `namespaceSelector` matches pods in the namespace of the policy.

## How the policies combine

The pod `probe` is now selected by two policies: the default deny, which allows nothing, and the allow policy, which allows one peer and one port. The allowed set is the union of the allow rules, so the result is exactly the rule of the allow policy. The default deny still protects every other pod of the namespace, including `shuttle` itself. Nobody can connect to `shuttle` because no policy allows ingress to it.

The picture shows the same two policies with a second server, `ledger`, as you meet it in the lab after this page. No policy allows ingress to `ledger`, so the default deny drops every request to it.

![Diagram: in namespace starfleet, default-deny-ingress selects every pod; allow-shuttle-to-probe lets shuttle reach probe on TCP 9898, while drifter and every request to ledger are dropped](images/default-deny-with-one-allowance.svg)

## Allow all traffic in one direction

The opposite of a default deny is an allow-all policy. It selects every pod and has one rule that is empty. An empty rule has no `from` and no `ports`, so it matches every peer on every port. This policy allows all ingress to every pod of the namespace:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-all-ingress
  namespace: starfleet
spec:
  podSelector: {}
  policyTypes:
  - Ingress
  ingress:
  - {}
```

Because policies add, this object wins over every other ingress policy in the namespace: no other policy can take away what it allows. An allow-all egress policy has the same shape, with `Egress` in `policyTypes` and `egress: [{}]`. Use it to open a namespace on purpose, for example during a migration, and keep in mind that it hides every narrower rule while it exists. Do not apply it to the playground.

The difference between allow all and deny all is one line. `ingress: [{}]` holds one rule that matches everything. Leaving out `ingress` while `policyTypes` lists `Ingress` holds no rule, so nothing matches.

## Reading a failure correctly

A dropped connection looks the same from the client whether the cause is a policy, a Service without endpoints or a pod that is not ready. Check in this order:

1. Does the Service have endpoints? `kubectl -n starfleet get endpointslices -l kubernetes.io/service-name=probe` shows the pod addresses behind the Service. An empty list means the Service selector matches no ready pod, and no policy is involved.
2. Is the pod ready? `kubectl -n starfleet get pods` shows the readiness state.
3. Which policies select the pod? `kubectl -n starfleet get networkpolicy` lists them, and `kubectl -n starfleet describe networkpolicy allow-shuttle-to-probe` prints the selector and the rules in a readable form.
4. Is the packet dropped by policy? Cilium records drops as flow events with the verdict `DROPPED`, and the Hubble observability tool can list them when it is enabled. Without Hubble, the timeout and the policy list are the evidence.

A refused connection (`curl` exit code 7, immediate) means that something answered with a reset, so the port is closed at the destination. A timeout (exit code 28) means that packets were dropped or never answered. Network policies usually cause timeouts, because the plugin drops packets silently.

## The cost of default deny on egress

Default deny for ingress is safe to introduce, because it affects only the arrivals at the selected pods. Default deny for egress is harder. Every pod that must resolve a name needs an egress rule for the cluster DNS service, and every pod that calls an external API needs a rule for that address. If you forget, the application fails with name resolution errors and not with a clear policy message. Plan the allow rules before you apply the egress deny.

## What you know now

You can isolate a whole namespace with an empty `podSelector`, open one connection with a second policy and verify both results from a real client. You also know that a timeout points to dropped packets and that the Service endpoints must be checked first.

A rule that names `app: shuttle` allows pods in one namespace only. The remaining question is how to select peers across namespaces, address ranges and several ports, and how to allow DNS when egress is closed.

## Common pitfalls

> [!WARNING]
> Do not forget the system pods. A default deny also closes the path that monitoring and the ingress controller use, and each of them needs its own allow rule.
>
> Do not expect `podSelector: {}` inside a `from` entry to match other namespaces. It matches only the pods of the policy namespace.
>
> Do not select the client pods in the allow policy. The `podSelector` at the top must select the pods that receive the traffic.
>
> Do not list both `Ingress` and `Egress` in `policyTypes` and then write only ingress rules. The pods then have no egress at all.
>
> Do not leave an allow-all policy in place by mistake. While it exists, every narrower rule for that direction is irrelevant.
