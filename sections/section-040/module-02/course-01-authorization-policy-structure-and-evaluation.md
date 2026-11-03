---
draft: true
exam_objectives:
- Implementing Pod-level Authentication and Authorization
---
# Authorization Policy Structure And Evaluation

An AuthorizationPolicy is read by istiod and sent to the sidecars of the workloads that it selects. The decision is made inside the sidecar that receives the request. This part explains the fields of a policy, the four actions and the order in which policies are evaluated.

## Where the decision is made

The sidecar of the target workload checks each incoming request against the policies that apply to it. The checking happens before the request reaches the application. A denied request never arrives at the application, so the application needs no access code of its own.

Because the check runs in the sidecar of the target, a policy protects a workload only when the workload has a sidecar. A pod without a sidecar is not covered by any AuthorizationPolicy.

## The structure of a policy

A policy has these main parts:

- `metadata.namespace` sets the scope. A policy without a selector applies to every workload in its namespace. A policy in `istio-system` applies to the whole mesh.
- `spec.selector.matchLabels` limits the policy to the workloads with these labels.
- `spec.action` is `ALLOW`, `DENY`, `AUDIT` or `CUSTOM`. The default is `ALLOW`.
- `spec.rules` is a list of rules. A rule has `from` (who calls), `to` (what is requested) and `when` (extra conditions).

Inside one rule, the fields `from`, `to` and `when` are combined with AND. Several entries inside `from` are combined with OR, and so are several entries inside `to`. Several rules are combined with OR.

## A policy that allows one workload

Save the policy to a file first, then apply it:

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

```sh
kubectl apply -f probe-allow-shuttle.yaml
```

The policy applies to the pods with the label `app: probe`. It allows a request when the caller has the identity of the service account `shuttle` in the namespace `starfleet`.

## What an ALLOW policy implies

Once at least one ALLOW policy applies to a workload, the default changes. A request is allowed only if some ALLOW policy matches it. A request that matches none is denied. The policy above therefore does two things: it allows `shuttle`, and it denies every other caller, even though the policy never names them.

Two special forms are useful to know:

- An ALLOW policy with an empty `spec` has no rules, so it matches nothing, and all requests to the selected workload are denied.
- An ALLOW policy with one empty rule, `rules: [{}]`, matches every request.

## The four actions

- `ALLOW` lets matching requests through, subject to the evaluation order below.
- `DENY` rejects matching requests, regardless of any ALLOW policy.
- `AUDIT` marks matching requests for audit logging and does not change the decision.
- `CUSTOM` hands the decision to an external authorization system that is set up in the mesh configuration.

## The evaluation order

When a request arrives, the sidecar evaluates the policies in this order:

1. If a CUSTOM policy matches, the external system decides. A denial there ends the evaluation.
2. If a DENY policy matches, the request is denied.
3. If there are no ALLOW policies for the workload, the request is allowed.
4. If an ALLOW policy matches, the request is allowed.
5. Otherwise, the request is denied.

The order has a practical meaning. A DENY policy always wins over an ALLOW policy. To block one caller out of many, write a DENY rule for that caller. To permit only a few callers, write ALLOW rules for them.

## What the caller sees

For an HTTP request, a denial returns the status `403` with a short body that says access was denied by RBAC (role-based access control, the name of the Envoy filter that enforces the rule). For a plain TCP connection, there is no HTTP status, and the connection is closed.

A caller outside the mesh never reaches this check under strict mode. The sidecar refuses its plain connection earlier, so it sees a connection failure and not a `403`.

## How policy changes spread

istiod watches the policies and pushes the result to the affected sidecars. The change takes effect within seconds and needs no restart of any pod. After you apply or delete a policy, wait a few seconds before you test.

## Common pitfalls

- Writing a policy in the wrong namespace and scoping it to nothing.
- Writing an ALLOW policy and being surprised that other callers are denied.
- Expecting AUDIT to deny anything.
- Testing at once after an apply, before the sidecars have the new rules.
