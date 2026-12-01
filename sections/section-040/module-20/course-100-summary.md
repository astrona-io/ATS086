# Summary

Authorization decides what a verified caller may do. Istio makes this decision in the sidecar of the target workload, before the request reaches the application. A workload without a sidecar is not protected by any AuthorizationPolicy.

An AuthorizationPolicy has a scope (its namespace, or the whole mesh from `istio-system`), an optional `selector`, an action and a list of rules. A rule names callers in `from`, requests in `to` and extra checks in `when`. Inside one rule, `from`, `to` and `when` must all match. Values in one field are alternatives, and separate rules are alternatives too.

The sidecar checks `CUSTOM` policies first, then `DENY`, then `ALLOW`. A matching DENY rule always wins. When no ALLOW policy selects a workload, a request that no DENY rule matched is allowed. Once any ALLOW policy selects it, only requests that match an ALLOW rule pass. `spec: {}` has no rules and denies everything; `rules: [{}]` has one empty rule and allows everything. `AUDIT` only marks requests for an audit plugin, and `CUSTOM` hands the decision to an external authorizer that is declared in `meshConfig.extensionProviders`.

`principals` and `namespaces` come from the peer certificate, so they need mutual TLS, and principals drop the `spiffe://` prefix. `methods`, `paths` and `ports` describe the request; ports are container ports. A `when` condition such as `request.headers[x-crew]` limits one rule. A denied HTTP request gets `403`, while a plain client under strict mode gets its connection reset.

Key facts to remember:

- DENY is checked before ALLOW and always wins.
- One ALLOW policy denies every request it does not list.
- `spec: {}` denies all; `rules: [{}]` allows all.
- When a request gets `403`, compare the principal with the caller's service account and the selector with the pod labels.

<!-- astrona:playground:destroy -->
