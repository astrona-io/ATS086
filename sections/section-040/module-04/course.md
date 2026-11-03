---
draft: true
exam_objectives:
- Implementing Pod-level Authentication and Authorization
---
# End-User Authentication With JWT

Mutual TLS proves which workload sends a request. It does not prove which person or client application stands behind it. For that, requests carry a JSON Web Token (JWT) that an identity provider signed. This module teaches how Istio verifies a JWT with a RequestAuthentication, how an AuthorizationPolicy turns the verified identity into an access decision, and how to tell the failure codes apart.

## Learning objectives

After this module you can:

- Describe the three parts of a JWT and the claims that Istio uses.
- Write a RequestAuthentication with an issuer and a JSON Web Key Set (JWKS).
- Explain why a request without a token still passes a RequestAuthentication.
- Require a valid token with an AuthorizationPolicy that uses `requestPrincipals`.
- Allow access by a claim with a `when` condition.
- Tell a 401 response from a 403 response.

## Before you start

You need to know sidecar proxies and the AuthorizationPolicy. The playground is the kind cluster with Istio 1.30.7 in sidecar mode:

| Namespace | Object | What it is |
| --- | --- | --- |
| `starfleet` | Deployment `probe` and Service `probe` | A small HTTP server on port 9898, with a sidecar |
| `starfleet` | Pods `shuttle` and `scout` | Client pods with `curl` and a sidecar |
| `starfleet` | ConfigMap `jwt-demo` | A public key set (key `jwks`) and a signed token (key `token`) |
| `outpost` | Pod `drifter` | A client pod without a sidecar |

The bootstrap creates a private key, signs the token with it and stores only the public key set and the token. The issuer in the token is `testing@starfleet.example` and the subject is `shuttle-user`.

Launch the playground:

<!-- astrona:playground -->

Check that the pods have two containers each and that the ConfigMap exists.

```sh
kubectl -n starfleet get pods
kubectl -n starfleet get configmap jwt-demo
```

## How the module is organised

The first part explains the JWT. The second part writes the RequestAuthentication. The third part requires a token with an AuthorizationPolicy, and a graded lab follows it. The fourth part reads failures. A summary closes the module.

## Words used in this module

- **Issuer** is the identity provider that signed the token, written in the claim `iss`.
- **Subject** is the user or client that the token describes, written in the claim `sub`.
- **JWKS** (JSON Web Key Set) is a JSON document with the public keys that verify token signatures.
- **Claim** is a field in the payload of a token.

## Common pitfalls

> [!WARNING]
> - Expecting a RequestAuthentication alone to block requests without a token.
> - Copying a token into a log or a shell history. It is a credential until it expires.
> - Trusting claims without a matching issuer. Only the signature makes a claim reliable.
