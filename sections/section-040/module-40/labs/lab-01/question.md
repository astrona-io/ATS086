---
draft: true
exam_objectives:
- Implementing Pod-level Authentication and Authorization
---
# Require A Valid JWT On A Workload

Solve this question on: `terminal`

Istio runs in sidecar mode. The namespace `starfleet` is injected and runs the Service `probe` and the client pods `shuttle` and `scout`. The ConfigMap `jwt-demo` in `starfleet` holds a public key set in the key `jwks` and a signed token in the key `token`. The issuer of the token is `testing@starfleet.example`. Today `probe` accepts every request. Make it accept only requests that carry a valid token from this issuer.

Connect to the cluster first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-lab-040-04-01)"
```

1. Create a RequestAuthentication named `probe-jwt` in `starfleet` that applies to the pods with the label `app: probe` and accepts the issuer `testing@starfleet.example` with the key set from the ConfigMap.
2. Create an AuthorizationPolicy named `probe-require-jwt` in `starfleet` that allows requests to the same pods only when they have a request principal.
3. When you finish, a request from `shuttle` with the valid token must return HTTP 200, a request with no token must return 403 and a request with the token `not-a-token` must return 401.

Do not change the ConfigMap or the workloads.
