---
draft: true
exam_objectives:
- Implementing Pod-level Authentication and Authorization
---
# Requiring A Token With AuthorizationPolicy

After the RequestAuthentication verifies a token, the request has an identity of the form `<iss>/<sub>`. An AuthorizationPolicy can use it. This part requires a valid token for all requests to `probe`, then narrows access to one subject and one claim.

## Requiring any valid token

The field `requestPrincipals` in a source matches the identity from the token. The value `*` matches any request that has one. A request without a token has none, so the ALLOW policy refuses it. Save this as `authorizationpolicy-require-jwt.yaml`:

```yaml
apiVersion: security.istio.io/v1
kind: AuthorizationPolicy
metadata:
  name: probe-require-jwt
  namespace: starfleet
spec:
  selector:
    matchLabels:
      app: probe
  action: ALLOW
  rules:
  - from:
    - source:
        requestPrincipals:
        - "*"
```

<!-- astrona:playground:renew -->

```sh
kubectl apply -f authorizationpolicy-require-jwt.yaml
```

Repeat the three requests from the previous test. The valid token prints `200`. The missing token now prints `403`, because the policy allows only requests that have an identity. The invalid token still prints `401`, since the proxy rejects it before authorization.

## Allowing one subject

To accept one subject, write the whole identity. Replace the rule in the file with this:

```yaml
  rules:
  - from:
    - source:
        requestPrincipals:
        - "testing@starfleet.example/shuttle-user"
```

A token from the same issuer with another subject now prints `403`.

## Allowing by a claim

A `when` condition can test any claim. The key `request.auth.claims[<name>]` reads a claim from the token. Add a condition to the rule:

```yaml
    when:
    - key: request.auth.claims[iss]
      values: ["testing@starfleet.example"]
```

Conditions in `when` are combined with AND, with the `from` and `to` blocks. This is the way to test claims such as `groups` or `scope` that the identity provider adds to the token.

## What you know now

The identity from a verified token is the issuer, a slash and the subject. `requestPrincipals: ["*"]` requires any valid token, and an exact value narrows it to one subject. The `when` condition tests single claims. Together with a RequestAuthentication, this closes the gap for requests without a token.

## Common pitfalls

> [!WARNING]
> - **Writing only the subject in `requestPrincipals`.** The value is `<iss>/<sub>`.
> - **Using the policy without the RequestAuthentication.** No request gets an identity, and every request is refused.
> - **Reading a claim that the token does not have.** The condition does not match and the request is refused.
