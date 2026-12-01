# Summary

Every pod runs as a ServiceAccount, and `default` is used when the pod names none. The API server knows a ServiceAccount as the user `system:serviceaccount:<namespace>:<name>`. The kubelet mounts a token that the API server issued through the TokenRequest API. The token is bound to the pod, expires (one hour by default), and the kubelet refreshes the file before it does.

The API server handles a request in two steps. Authentication checks the token and names the identity. Authorization compares the identity with the roles bound to it. A missing, expired or invalid token gives `401`. A valid token without permission gives `403`. A new ServiceAccount can read only discovery information.

RBAC is additive and has no deny rules. A Role lists `apiGroups`, `resources` and `verbs` in one namespace, and a RoleBinding gives the Role to subjects such as a ServiceAccount. `kubectl auth can-i ... --as=system:serviceaccount:<namespace>:<name>` tests the result without opening the pod. Narrow verbs, named subjects and no wildcards keep a permission small.

Tokens are credentials, so limit them. A pod that never calls the API server should set `automountServiceAccountToken: false`. A pod that must authenticate to another service can use a projected token with its own audience and a short lifetime. One ServiceAccount per workload keeps permissions separate.

Key facts to remember:

- `401` means authentication failed; `403` means authorization refused.
- A Role and a RoleBinding work in one namespace only.
- `automountServiceAccountToken: false` removes the mounted token; the pod setting overrides the ServiceAccount.
- A projected token carries an audience and a lifetime.

<!-- astrona:playground:destroy -->
