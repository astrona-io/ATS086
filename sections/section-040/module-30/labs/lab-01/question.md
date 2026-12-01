# Grant Least-Privilege Pod Access

The namespace `starfleet-086-040-03-01` runs the pods `shuttle` and `scout`, each with its own service account of the same name. A tool in `shuttle` must read the pods of the namespace through the Kubernetes API with the token that Kubernetes mounts into the pod. `scout` must not get that access.

1. Create a Role named `pod-reader` in `starfleet-086-040-03-01` that allows only the verbs `get` and `list` on `pods`.
2. Create a RoleBinding named `shuttle-pod-reader` that grants the Role `pod-reader` to the service account `shuttle` only.
3. Make sure the service account `scout` cannot list pods and that no RoleBinding names it.
4. Make sure a call from inside `shuttle` to `https://kubernetes.default.svc/api/v1/namespaces/starfleet-086-040-03-01/pods`, sent with the mounted token, returns HTTP 200, and the same call from `scout` returns HTTP 403.

Do not change the pods or the service accounts.
