# Reading Failures: 401 And 403

JWT failures all look like a refused request, but the two status codes mean different things and have different fixes. This page lists the causes of each and the evidence that shows them.

## Two codes, two components

![A request token is verified by RequestAuthentication, which returns 401 on a bad token, then checked by AuthorizationPolicy, which returns 403 on refusal](images/jwt-401-403.svg)

A `401` comes from the verification step of the sidecar proxy: the token is present but invalid. A `403` comes from the authorization step: the token is valid, or absent, but no policy allows the request. Fix a `401` in the token or in the RequestAuthentication. Fix a `403` in the AuthorizationPolicy.

## Causes of 401

- The token has expired. The `exp` claim is in the past.
- The `iss` claim does not match any `issuer` in the `jwtRules`.
- The key set does not contain the `kid` of the token, or holds another key.
- The token is not sent in the place that the rule expects.

The response body names the reason. Print it.

```sh
kubectl -n starfleet exec shuttle -c client -- curl -s -m 5 -H "Authorization: Bearer not-a-token" http://probe.starfleet:9898/healthz; echo
```

The body is a short text from the Envoy JWT filter, for example that the token is expired, that the issuer is not configured, or that the verification failed. Read it before you change anything.

## Causes of 403

- No `requestPrincipals` rule matches the identity.
- The `when` condition reads a claim that the token does not carry.
- Another policy, such as a DENY policy, matches first.
- The policy selector or namespace is wrong.

For a 403, the body is a short text from the Envoy RBAC (role-based access control) filter, which is the filter that enforces AuthorizationPolicy.

## Evidence from the proxy

The sidecar of the destination logs each request. Read the last lines and look at the response code and the flags.

```sh
kubectl -n starfleet logs deploy/probe -c istio-proxy --tail=5
```

A request that the proxy rejected before it reached the application is visible here, and the application log is silent for it.

## The clock

The `exp` and `iat` claims depend on the clocks of the issuer and the proxy. If the clocks differ by more than a few seconds, a token that was just issued can be rejected as not yet valid or expired. Keep node clocks synchronised.

## What you know now

A 401 means that the proxy rejected the token. A 403 means that authorization refused the request. The body and the proxy log name the cause. Expiry, issuer and key mismatches cause 401. A missing identity, a wrong claim or another policy causes 403.

## Common pitfalls

> [!WARNING]
> - **Editing the AuthorizationPolicy to fix a 401.** The token never reached authorization.
> - **Editing the RequestAuthentication to fix a 403.** Verification already passed.
> - **Ignoring clock differences.** Fresh tokens fail when the clocks differ.
