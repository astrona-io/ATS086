---
exam_objectives:
- Implementing Pod-level Authentication and Authorization
---
# Playground Guide: Grant Least-Privilege Pod Access

Work in a shell on your own computer. `kubectl`, the Kubernetes command-line tool, normally already points at the playground cluster after the playground starts. A kubeconfig is the file that tells `kubectl` which cluster to use and which credentials to send. To be sure that you work on the playground and not on another cluster, select the playground's kubeconfig and check the context:

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-playground-040-03)"
test "$(kubectl config current-context)" = "kind-astro-ats-086-playground-040-03" || exit 1
```

The `test` line stops the shell when the context belongs to another cluster. Keep this shell open while you work through the pages of the module.

## Look at the starting state

This playground is a `kind` cluster with the default network plugin and no mesh. The `starfleet` namespace runs the `shuttle` and `scout` client pods, each with its own ServiceAccount. No Role or RoleBinding exists in `starfleet`. Check what each ServiceAccount may do:

```sh
kubectl -n starfleet get pods -o custom-columns=NAME:.metadata.name,SA:.spec.serviceAccountName
kubectl auth can-i list pods -n starfleet --as=system:serviceaccount:starfleet:shuttle
```

The answer is `no`.

## Grant a narrow permission

Save this as `role-pod-reader.yaml`:

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: pod-reader
  namespace: starfleet
rules:
- apiGroups:
  - ""
  resources:
  - pods
  verbs:
  - get
  - list
```

Save this as `rolebinding-shuttle-pod-reader.yaml`:

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: shuttle-pod-reader
  namespace: starfleet
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: Role
  name: pod-reader
subjects:
- kind: ServiceAccount
  name: shuttle
  namespace: starfleet
```

Apply both:

```sh
kubectl apply -f role-pod-reader.yaml -f rolebinding-shuttle-pod-reader.yaml
```

## Check the result

```sh
kubectl auth can-i list pods -n starfleet --as=system:serviceaccount:starfleet:shuttle
kubectl auth can-i list pods -n starfleet --as=system:serviceaccount:starfleet:scout
kubectl -n starfleet exec shuttle -- sh -c 'curl -s -m 8 -o /dev/null -w "%{http_code}\n" --cacert /var/run/secrets/kubernetes.io/serviceaccount/ca.crt -H "Authorization: Bearer $(cat /var/run/secrets/kubernetes.io/serviceaccount/token)" https://kubernetes.default.svc/api/v1/namespaces/starfleet/pods'
```

The first check prints `yes`, the second prints `no`, and the request from the pod prints `200`. The same request from `scout` prints `403`.

## Clean up

```sh
kubectl -n starfleet delete rolebinding shuttle-pod-reader
kubectl -n starfleet delete role pod-reader
```

## Common pitfalls

> [!WARNING]
> - **Leaving out the namespace of the ServiceAccount subject.** The binding then names no real account.
> - **Writing `core` as the API group.** The core group is the empty string.
> - **Reading `403` as a bad token.** A bad token gives `401`; `403` means a missing permission.
