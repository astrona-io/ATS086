# Grant Least-Privilege Pod Access: Solution

Connect to the cluster first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-lab-040-03-01)"
```

## Step 1: Check the starting state

```sh
kubectl auth can-i list pods -n starfleet --as=system:serviceaccount:starfleet:shuttle
```

The answer is `no`.

## Step 2: Create the Role

A Role lists verbs on resources in one namespace. The core API group is the empty string. Save this as `role-pod-reader.yaml`:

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

Apply it:

```sh
kubectl apply -f role-pod-reader.yaml
```

## Step 3: Bind it to shuttle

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

Apply it:

```sh
kubectl apply -f rolebinding-shuttle-pod-reader.yaml
```

## Step 4: Check the permissions

```sh
kubectl auth can-i list pods -n starfleet --as=system:serviceaccount:starfleet:shuttle
kubectl auth can-i list pods -n outpost --as=system:serviceaccount:starfleet:shuttle
kubectl auth can-i list secrets -n starfleet --as=system:serviceaccount:starfleet:shuttle
kubectl auth can-i list pods -n starfleet --as=system:serviceaccount:starfleet:scout
```

The first command must print `yes` and the others `no`. Then call the API server from the pod:

```sh
kubectl -n starfleet exec shuttle -- sh -c 'curl -s -m 8 -o /dev/null -w "%{http_code}\n" --cacert /var/run/secrets/kubernetes.io/serviceaccount/ca.crt -H "Authorization: Bearer $(cat /var/run/secrets/kubernetes.io/serviceaccount/token)" https://kubernetes.default.svc/api/v1/namespaces/starfleet/pods'
```

The request must print 200.

Submit with `astrona submit -c sections/section-040/module-03/labs/lab-01`, then remove the environment with `astrona destroy ats-086-lab-040-03-01`.

## Common pitfalls

> [!WARNING]
> A ClusterRoleBinding would also make the checks for `starfleet` pass, but it fails the check for `outpost`. Use a Role and a RoleBinding in the namespace.
