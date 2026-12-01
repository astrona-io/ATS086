---
draft: true
exam_objectives:
- Implementing Pod-level Authentication and Authorization
---
# Summary

Every pod runs as a ServiceAccount. The API server knows it as the user `system:serviceaccount:<namespace>:<name>`. The kubelet mounts a signed token that is bound to the pod and short lived, and it refreshes the file before it expires.

The API server handles a request in two steps. Authentication checks the token and names the identity. Authorization compares the identity with the roles bound to it. A bad or expired token gives 401. A valid token without permission gives 403. A new ServiceAccount can only read discovery information.

RBAC is additive. A Role lists verbs on resources in one namespace, and a RoleBinding gives the Role to a ServiceAccount. The check `kubectl auth can-i` with `--as` tests the result without opening the pod. Narrow rules, named subjects and no wildcards keep the permission small.

Tokens are credentials, so limit them. Pods that never call the API server should not mount a token. A pod that must authenticate to another service can use a projected token with its own audience and a short lifetime. One ServiceAccount per workload keeps permissions separate.

- 401 means authentication failed; 403 means authorization refused.
- A Role works in one namespace only.
- `automountServiceAccountToken: false` removes the mounted token.
- A projected token carries an audience and a lifetime.

<!-- astrona:playground:destroy -->
