# Grant Least-Privilege Pod Access — Solution

You solve this lab with one Role and one RoleBinding. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: look at the starting state

A service account becomes the user `system:serviceaccount:<namespace>:<name>` when it talks to the API server. `kubectl auth can-i --as` asks the API server what that user may do:

```sh
kubectl -n starfleet-086-040-03-01 get serviceaccount,role,rolebinding
kubectl auth can-i list pods -n starfleet-086-040-03-01 --as=system:serviceaccount:starfleet-086-040-03-01eck `role-pod-reader`)

A Role lists what is allowed in one namespace. Pods are in the core API group, which is written as an empty string. Save this as `role-pod-reader.yaml`:

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: pod-reader
  namespace: starfleet-086-040-03-01
rules:
- apiGroups:
  - ""
  resources:
  - pods
  verbs:
  - get
  - list
```

Apply it:

```sh
kubectl apply -f role-pod-reader.yaml
```

## Step 3: bind it to shuttle (checks `binding-shuttle` and `scout-has-no-access`)

A RoleBinding gives the Role to subjects. Save this as `rolebinding-shuttle-pod-reader.yaml`:

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: shuttle-pod-reader
  namespace: starfleet-086-040-03-01
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: Role
  name: pod-reader
subjects:
- kind: ServiceAccount
  name: shuttle
  namespace: starfleet-086-040-03-01
```

Apply it and ask the API server again:

```sh
kubectl apply -f rolebinding-shuttle-pod-reader.yaml
kubectl auth can-i list pods -n starfleet-086-040-03-01 --as=system:serviceaccount:starfleet-086-040-03-01uttle
kubectl auth can-i list pods -n starfleet-086-040-03-01 --as=system:serviceaccount:starfleet-086-040-03-01all the API from the pods (check `pod-call-returns-200`)

```sh
for pod in shuttle scout; do
  kubectl -n starfleet-086-040-03-01 exec $pod -c client -- sh -c 'd=/var/run/secrets/kubernetes.io/serviceaccount; curl -s -m 5 -o /dev/null -w "%{http_code}\n" --cacert $d/ca.crt -H "Authorization: Bearer $(cat $d/token)" https://kubernetes.default.svc/api/v1/namespaces/starfleet-086-040-03-01/pods'
done
```

`shuttle` prints `200` and `scout` prints `403`. The single quotes make the inner shell in the pod read the token, not your own shell.

## Step 5: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> A subject of kind `ServiceAccount` needs its `namespace`. Without it the API server rejects the RoleBinding.
>
> `roleRef` cannot be changed after you create a RoleBinding. To point at another Role, delete the binding and create it again.
>
> A ClusterRoleBinding grants the rights in every namespace. Use a RoleBinding for one namespace.
