# Pod Identity With ServiceAccount Tokens And RBAC

A pod that calls the Kubernetes API server must prove who it is. The API server must then decide what that identity may do. Kubernetes does this without any service mesh. Each pod runs as a ServiceAccount and receives a signed token. The API server checks the token and then the role bindings. This module teaches that path and the settings that limit it.

## What you will learn

After this module, you can:

- explain what a ServiceAccount is and which token a pod receives;
- call the API server from a pod with its token and read a `401` or `403` response;
- write a Role and a RoleBinding that give one ServiceAccount a narrow permission;
- test permissions with `kubectl auth can-i --as`;
- limit tokens with `automountServiceAccountToken`, audiences and lifetimes.

## How the module is laid out

**ServiceAccounts And The Token A Pod Receives** shows the identity and the mounted token. **Calling The API Server From A Pod** sends a request with that token and reads the two failure codes. **Roles And RoleBindings** grants a narrow permission, and a graded lab follows it. **Limiting Tokens: Automount, Audience And Lifetime** closes the module with the settings that reduce the risk of a stolen token.

## Before you start

You should know pods, namespaces and YAML, and be able to use `kubectl apply` and `kubectl exec`.

## Your playground

Your playground is a `kind` cluster that runs Kubernetes v1.37 with the default network plugin and no mesh. The cluster runs these workloads:

| Namespace | Object | What it is |
| --- | --- | --- |
| `starfleet` | ServiceAccount and pod `shuttle` | A client pod with `curl`, running as the ServiceAccount `shuttle` |
| `starfleet` | ServiceAccount and pod `scout` | A client pod with `curl`, running as the ServiceAccount `scout` |
| `outpost` | Namespace | A second namespace for permission tests |

Start your playground now and keep it running while you read:

<!-- astrona:playground -->

Check that both pods run and which ServiceAccount each one uses:

```sh
kubectl -n starfleet get pods -o custom-columns=NAME:.metadata.name,SA:.spec.serviceAccountName,STATUS:.status.phase
```

No Role or RoleBinding exists in `starfleet` yet, so neither ServiceAccount can read pods.

## Terms used in this module

- **ServiceAccount**: a Kubernetes object that gives the processes in a pod an identity.
- **Token**: a signed JSON Web Token (JWT) that proves the identity of a ServiceAccount to the API server.
- **RBAC** (role-based access control): the API server feature that allows or denies a request from the roles bound to the caller.
- **Verb**: the action in a request, such as `get`, `list` or `create`.
