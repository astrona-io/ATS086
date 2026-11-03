# Overview: End-User Authentication With JWT (Playground)

This is a playground, not a lab. It starts a fresh kind cluster (Kubernetes v1.35.0) with Istio 1.30.7 in sidecar mode, creates the example workloads and a signed test token, and waits. There is no task, no `astrona submit` and no pass or fail.

Connect to it first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-playground-040-04)"
```

## What is in the cluster

| Namespace | Object | What it is |
| --- | --- | --- |
| `starfleet` | Deployment `probe` and Service `probe` | A small HTTP server (podinfo) on port 9898, with a sidecar |
| `starfleet` | Pods `shuttle` and `scout` | Client pods with `curl` and a sidecar |
| `starfleet` | ConfigMap `jwt-demo` | The key `jwks` holds the public key set and the key `token` holds a signed token |
| `outpost` | Pod `drifter` | A client pod without a sidecar |

The token has the issuer `testing@starfleet.example` and the subject `shuttle-user`. It is valid for 30 days after the start.

## Practice tasks

- Decode the payload of the token and read its claims.
- Create a RequestAuthentication for `probe` with the key set from the ConfigMap, and send requests with a valid, a missing and an invalid token.
- Add an AuthorizationPolicy that requires a valid token, and repeat the requests.
- Narrow the policy to the subject `shuttle-user`, then to a claim with a `when` condition.
- Read the response body and the sidecar log of a rejected request.
