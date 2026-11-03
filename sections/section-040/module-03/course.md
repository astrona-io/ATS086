---
draft: true
exam_objectives:
- Implementing Pod-level Authentication and Authorization
---
# Pod Identity With ServiceAccount Tokens And RBAC

A pod that calls the Kubernetes API server must prove who it is, and the API server must decide what that identity may do. Kubernetes does this without any service mesh: each pod runs as a ServiceAccount, receives a signed token, and the API server checks the token and the role bindings. This module teaches that path and the settings that limit it.

## Learning objectives

After this module you can:

- Explain what a ServiceAccount is and which token a pod receives.
- Call the API server from a pod with its token and read a 401 or 403 response.
- Write a Role and a RoleBinding that give one ServiceAccount a narrow permission.
- Test permissions with `kubectl auth can-i`.
- Limit tokens with `automountServiceAccountToken`, audiences and lifetimes.

## Before you start

You need to know pods, namespaces and YAML. The playground is a two-node kind cluster with the default network plugin and no mesh:

| Namespace | Object | What it is |
| --- | --- | --- |
| `starfleet` | ServiceAccount and Pod `shuttle` | A client pod with `curl`, running as the ServiceAccount `shuttle` |
| `starfleet` | ServiceAccount and Pod `scout` | A client pod with `curl`, running as the ServiceAccount `scout` |
| `outpost` | Namespace | A second namespace for permission tests |

Launch the playground:

<!-- astrona:playground -->

Check that both pods run.

```sh
kubectl -n starfleet get pods -o wide
```

## How the module is organised

The first part shows the token that a pod receives. The second part calls the API server with it. The third part writes the Role and RoleBinding, and a graded lab follows it. The fourth part limits tokens. A summary closes the module.

## Words used in this module

- **ServiceAccount** is a Kubernetes object that gives the processes in a pod an identity.
- **Token** is a signed JSON Web Token (JWT) that proves the identity of a ServiceAccount to the API server.
- **RBAC** (role-based access control) is the API server feature that allows or denies a request from the roles bound to the caller.
- **Verb** is the action in a request, such as `get`, `list` or `create`.

## Common pitfalls

> [!WARNING]
> - Confusing authentication and authorization. A valid token proves who you are and grants nothing.
> - Using the `default` ServiceAccount for every workload. All of them then share one identity.
> - Granting a ClusterRole by default where a namespaced Role is enough.
