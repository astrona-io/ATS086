---
draft: true
exam_objectives:
- Implementing Pod-level Authentication and Authorization
---
# Summary

Authorization decides what a verified caller may do. Istio makes this decision in the sidecar of the target workload, before the request reaches the application.

## What you learned

An AuthorizationPolicy has a scope, an optional selector, an action and a list of rules. A rule names callers with principals, namespaces or address ranges, and it names requests with methods, paths and ports. Fields inside one rule must all match. Entries in one list are alternatives.

The actions are `ALLOW`, `DENY`, `AUDIT` and `CUSTOM`. The sidecar evaluates CUSTOM first, then DENY, then ALLOW. When any ALLOW policy applies to a workload, every request that no ALLOW rule matches is denied. A denied HTTP request returns `403`.

A principal comes from the certificate of the caller, so identity rules need mutual TLS. Strict mode and an ALLOW policy by principal together give a workload that only named identities can reach.

- A policy protects only workloads that have a sidecar.
- DENY always wins over ALLOW.
- One ALLOW policy denies every caller that it does not list.
- Compare the principal with the service account when a request is denied.

Source fields name the caller by identity, namespace or address, and operation fields name the port, method and path. Values in one field are alternatives, and different fields must all match. A policy with no rules denies everything, and a policy with one empty rule allows everything.

<!-- astrona:playground:destroy -->
