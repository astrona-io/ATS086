---
draft: true
exam_objectives:
- Implementing Pod-level Authentication and Authorization
---
# Roles And RoleBindings

A Role lists permissions in one namespace, and a RoleBinding gives them to subjects. The model is additive: there are no deny rules, and an identity gets the union of every role bound to it. This part writes a narrow role for `shuttle` and tests it from outside and inside the pod.

## A Role

A rule in a Role has three lists: `apiGroups`, `resources` and `verbs`. The core API group is written as an empty string. Save this as `role-pod-reader.yaml`:

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: pod-reader
  namespace: starfleet
rules:
- apiGroups: [""]
  resources: ["pods"]
  verbs: ["get", "list"]
```

<!-- astrona:playground:renew -->

```sh
kubectl apply -f role-pod-reader.yaml
```

The Role gives no permission by itself. A RoleBinding connects it to a subject.

## A RoleBinding

Save this as `rolebinding-shuttle-pod-reader.yaml`:

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: shuttle-pod-reader
  namespace: starfleet
subjects:
- kind: ServiceAccount
  name: shuttle
  namespace: starfleet
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: Role
  name: pod-reader
```

```sh
kubectl apply -f rolebinding-shuttle-pod-reader.yaml
```

The `roleRef` of a binding cannot be changed later. To point a binding at another role, delete and create it again.

## Testing the permission

The command `kubectl auth can-i` asks the API server whether an identity may do an action. The option `--as` impersonates the ServiceAccount.

```sh
kubectl auth can-i list pods -n starfleet --as=system:serviceaccount:starfleet:shuttle
kubectl auth can-i list pods -n outpost --as=system:serviceaccount:starfleet:shuttle
kubectl auth can-i list pods -n starfleet --as=system:serviceaccount:starfleet:scout
```

The first command prints `yes`. The second and third print `no`: a Role works only in its own namespace, and the binding names only `shuttle`. Repeat the request from inside the pod to confirm.

```sh
kubectl -n starfleet exec shuttle -- sh -c 'curl -s -m 8 -o /dev/null -w "%{http_code}\n" --cacert /var/run/secrets/kubernetes.io/serviceaccount/ca.crt -H "Authorization: Bearer $(cat /var/run/secrets/kubernetes.io/serviceaccount/token)" https://kubernetes.default.svc/api/v1/namespaces/starfleet/pods'
```

The request prints `200` now. The token is the same as before, and only the authorization result changed.

## Narrower rules

A rule can limit access to named objects with `resourceNames`, and to a sub-resource such as `pods/log`. Use the smallest verbs that the workload needs. Write `get` and `list` for reading, and avoid the wildcard `*`.

## What you know now

A Role lists verbs on resources in a namespace. A RoleBinding gives it to a ServiceAccount. Permissions add up, and the check `kubectl auth can-i --as` tests them. A narrow binding for one ServiceAccount does not change any other identity.

## Common pitfalls

> [!WARNING]
> - **Forgetting the namespace in the subject.** A ServiceAccount of another namespace is a different subject.
> - **Using `*` for verbs or resources.** The role grows silently when new resources appear.
> - **Using a ClusterRoleBinding for a namespaced need.** The permission then applies in every namespace.
