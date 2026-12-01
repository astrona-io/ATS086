---
draft: true
exam_objectives:
- Implementing Pod-level Authentication and Authorization
---
# ServiceAccounts And The Token A Pod Receives

Every pod runs as a ServiceAccount. If the pod specification names none, Kubernetes uses the ServiceAccount `default` of the namespace. This part shows the identity that results and the token that the kubelet places in the pod.

## The identity of a ServiceAccount

The API server writes the identity of a ServiceAccount as a user name of the form `system:serviceaccount:<namespace>:<name>`. The command `kubectl auth whoami` prints the identity of the caller. With `--as`, it prints the identity that the API server derives for another user.

<!-- astrona:playground:renew -->

```sh
kubectl auth whoami --as=system:serviceaccount:starfleet:shuttle
```

The output names the user `system:serviceaccount:starfleet:shuttle` and the groups that Kubernetes adds for every ServiceAccount.

## The mounted token

The kubelet is the agent on each node that starts the pods. It mounts a volume into every container that has the token, the certificate of the cluster CA (certificate authority) and the namespace.

```sh
kubectl -n starfleet exec shuttle -- ls /var/run/secrets/kubernetes.io/serviceaccount
```

The directory holds three files: `ca.crt`, `namespace` and `token`. The token is a JWT. The kubelet requests it from the API server through the TokenRequest API. It is bound to the pod, so the API server rejects it when the pod is deleted.

## A token expires

The token in the pod is short lived. The default lifetime is one hour, and the kubelet refreshes the file before it expires. A program that reads the file once at start and never again works for the first hour and then fails. Client libraries for Kubernetes read the file again on a schedule.

You can also request a token yourself for a test. The command prints a token that is valid for the duration that you set.

```sh
kubectl -n starfleet create token shuttle --duration=10m
```

The output is a long string of three parts separated by dots: a header, the claims and a signature.

## What you know now

A pod runs as one ServiceAccount, and the API server sees the user `system:serviceaccount:<namespace>:<name>`. The kubelet mounts a short-lived token, bound to the pod, and refreshes it. The next question is what the API server does when a pod sends the token.

## Common pitfalls

> [!WARNING]
> - **Reading the token once at program start.** The file changes about every hour.
> - **Copying a token into a ConfigMap or an image.** It is a credential.
> - **Forgetting that the namespace is part of the identity.** `shuttle` in two namespaces are two identities.
