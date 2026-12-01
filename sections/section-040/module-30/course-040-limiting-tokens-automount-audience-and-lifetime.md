---
draft: true
exam_objectives:
- Implementing Pod-level Authentication and Authorization
---
# Limiting Tokens: Automount, Audience And Lifetime

A mounted token is a credential that every process in the pod can read. If a pod never calls the API server, it should not have one. If it needs a token for another service, the token should be valid for that service only. This part shows three settings that reduce the risk.

## Turning off the automatic mount

Most application pods do not talk to the API server. For these pods, set `automountServiceAccountToken: false`. The kubelet then mounts no token, and a compromised process has nothing to steal. The field exists in the pod specification and on the ServiceAccount itself. A value in the pod overrides the value on the ServiceAccount.

Save this as `pod-no-token.yaml`:

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: probe-client
  namespace: starfleet
spec:
  serviceAccountName: scout
  automountServiceAccountToken: false
  containers:
  - name: client
    image: curlimages/curl:8.22.0
    command: ["sh", "-c", "while true; do sleep 30; done"]
```

<!-- astrona:playground:renew -->

```sh
kubectl apply -f pod-no-token.yaml
kubectl -n starfleet wait --for=condition=Ready pod/probe-client --timeout=120s
kubectl -n starfleet exec probe-client -- ls /var/run/secrets/kubernetes.io/serviceaccount
```

The last command fails because the directory does not exist.

## Tokens for another audience

A token has an audience claim, which names who may accept it. The token that the kubelet mounts by default has the API server as its audience. A pod that must authenticate to another service asks for a projected token with its own audience and lifetime. Save this as `pod-audience-token.yaml`:

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: probe-audience
  namespace: starfleet
spec:
  serviceAccountName: scout
  automountServiceAccountToken: false
  containers:
  - name: client
    image: curlimages/curl:8.22.0
    command: ["sh", "-c", "while true; do sleep 30; done"]
    volumeMounts:
    - name: probe-token
      mountPath: /var/run/secrets/probe
  volumes:
  - name: probe-token
    projected:
      sources:
      - serviceAccountToken:
          audience: probe.starfleet
          expirationSeconds: 600
          path: token
```

```sh
kubectl apply -f pod-audience-token.yaml
kubectl -n starfleet wait --for=condition=Ready pod/probe-audience --timeout=120s
kubectl -n starfleet exec probe-audience -- ls /var/run/secrets/probe
```

The directory holds the file `token`. The service `probe` can verify the token with the TokenReview API and must check that the audience is `probe.starfleet`. A token for another audience is refused, so a leaked token cannot be replayed against the API server. The lifetime is 600 seconds, and the kubelet refreshes the file.

## Why separate ServiceAccounts matter

The authorization model grants permissions to identities. If every pod uses the `default` ServiceAccount, a permission that one workload needs is available to all of them. Create one ServiceAccount per workload, bind only what it needs, and set `serviceAccountName` explicitly.

## What you know now

Pods that do not call the API server need no token, and `automountServiceAccountToken: false` removes it. A projected token can carry its own audience and a short lifetime for a specific service. One ServiceAccount per workload keeps permissions separate.

## Common pitfalls

> [!WARNING]
> - **Leaving the automatic mount on for every pod.** A compromised process can read a credential it never needs.
> - **Accepting a token without checking its audience.** A token meant for another service would be accepted.
> - **Setting a very long lifetime.** The token stays valid after the pod no longer needs it.
