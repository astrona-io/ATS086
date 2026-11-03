---
draft: true
exam_objectives:
- Implementing Pod-level Authentication and Authorization
---
# Deny And Default Deny Patterns

Most real policy sets use a small number of patterns. They start from a default that denies everything, then add allow policies for known callers, and use DENY policies for exceptions that must never be allowed. This part shows the patterns and the few lines of YAML that create each one.

## Deny everything in a namespace

An ALLOW policy with no rules allows nothing, so every request to the selected workloads is denied. With no selector, it applies to every workload in its namespace.

Save this as `authorizationpolicy-deny-all.yaml`:

```yaml
apiVersion: security.istio.io/v1
kind: AuthorizationPolicy
metadata:
  name: deny-all
  namespace: starfleet
spec: {}
```

<!-- astrona:playground:renew -->

Apply it and send a request from `shuttle`.

```sh
kubectl apply -f authorizationpolicy-deny-all.yaml
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

The request prints `403`. The policy has no `action`, so the action is the default `ALLOW`, and it has no `rules`, so no request matches. A policy created in the root namespace, `istio-system` by default, applies to the whole mesh in the same way.

## Open one path

Policies add up. After the deny-all policy, add the narrow ALLOW policy for one caller. Save this as `authorizationpolicy-allow-shuttle.yaml`:

```yaml
apiVersion: security.istio.io/v1
kind: AuthorizationPolicy
metadata:
  name: allow-shuttle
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

```sh
kubectl apply -f authorizationpolicy-allow-shuttle.yaml
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
kubectl -n starfleet exec scout -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

The `shuttle` request prints `200`, and the `scout` request prints `403`. The deny-all policy stays in place and still protects every other workload.

## An exception with DENY

A DENY policy removes access even for callers that an ALLOW policy lists. Use it for rules that must never be broken, such as no `DELETE` requests from anyone.

Save this as `authorizationpolicy-deny-delete.yaml`:

```yaml
apiVersion: security.istio.io/v1
kind: AuthorizationPolicy
metadata:
  name: deny-delete
  namespace: starfleet
spec:
  selector:
    matchLabels:
      app: probe
  action: DENY
  rules:
  - to:
    - operation:
        methods:
        - DELETE
```

DENY policies are evaluated first, so a `DELETE` is rejected before any ALLOW policy is checked. The rule keeps working when someone later adds a broader ALLOW policy.

## A policy that looks like deny-all and is not

The difference between `spec: {}` and a policy with `rules: [{}]` matters. The first has no rules and allows nothing. The second has one empty rule, which matches every request, and it allows everything. Reading the YAML slowly is part of the job.

## Checking which policies apply

List the policies in the namespace and read their selectors and actions together.

```sh
kubectl -n starfleet get authorizationpolicy
```

A request that gets `403` is the result of the combined set: either a DENY matched, or ALLOW policies exist and none matched. The sidecar log of the destination names the policy that decided, and the log line also says whether a policy denied the request.

## What you know now

An ALLOW policy without rules denies everything, and the root namespace extends it to the mesh. Narrow ALLOW policies open single paths, and DENY policies remove access that must never exist. An empty rule is the opposite of no rules.

## Common pitfalls

> [!WARNING]
> - **Confusing `spec: {}` with a policy that has an empty rule.** One denies all, the other allows all.
> - **Putting a deny-all policy in `istio-system` by accident.** It applies to the whole mesh.
> - **Testing only the denied caller.** Confirm the allowed caller works after each change.
