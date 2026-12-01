# Calling The API Server From A Pod

The API server answers a request in two steps. First it authenticates: is the token valid, and which identity does it name? Then it authorizes: may that identity do this? This page sends a request from a pod and reads the two different failure codes.

## Where the API server is

Inside the cluster, the API server is reachable at the name `kubernetes.default.svc`. A pod sends a request there with the token as a bearer token and the cluster certificate as the trusted CA.

```sh
kubectl -n starfleet exec shuttle -- sh -c 'curl -s -m 8 -o /dev/null -w "%{http_code}\n" --cacert /var/run/secrets/kubernetes.io/serviceaccount/ca.crt -H "Authorization: Bearer $(cat /var/run/secrets/kubernetes.io/serviceaccount/token)" https://kubernetes.default.svc/api/v1/namespaces/starfleet/pods'
```

The request prints `403`. The token is valid, so the step of authentication passed, but the identity has no permission to list pods. The shell inside the pod expands the `$(cat ...)` part, because the single quotes keep the host shell from doing it.

## 401 and 403

![A pod token is first authenticated, giving 401 on failure, then authorized against role bindings, giving 403 on refusal](images/token-authn-authz.svg)

A response with `401` (Unauthorized) means that authentication failed: the token is missing, expired or invalid. A response with `403` (Forbidden) means that authentication passed and authorization refused. Mixing them up wastes time. A `401` is fixed with the token. A `403` is fixed with a role binding.

Send a request with a wrong token to see the difference.

```sh
kubectl -n starfleet exec shuttle -- curl -s -m 8 -o /dev/null -w '%{http_code}\n' --cacert /var/run/secrets/kubernetes.io/serviceaccount/ca.crt -H "Authorization: Bearer not-a-token" https://kubernetes.default.svc/api/v1/namespaces/starfleet/pods
```

The request prints `401`.

## The default permissions

A new ServiceAccount has almost no permissions. Kubernetes binds every authenticated identity to a small set of discovery roles, which allow reading the version and the list of API resources. That is why `403` appears for pods. An identity can read public discovery data and nothing else.

## What you know now

The pod authenticates with its token. The API server answers 401 for a bad token and 403 for a missing permission. A new ServiceAccount is allowed to discover the API and nothing more. A Role and a RoleBinding grant the rest.

## Common pitfalls

> [!WARNING]
> - **Treating 403 as a network error.** The request arrived and was refused.
> - **Skipping `--cacert`.** The TLS check fails before the token is read.
> - **Printing tokens into logs.** Anyone who reads the log can reuse a token until it expires.
