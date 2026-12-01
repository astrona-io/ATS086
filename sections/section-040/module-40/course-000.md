# End-User Authentication With JWT

Mutual TLS proves which workload sends a request. It does not prove which person or client application stands behind it. For that, requests carry a JSON Web Token (JWT) that an identity provider signed. This module shows how Istio verifies a JWT with a RequestAuthentication. It also shows how an AuthorizationPolicy turns the verified identity into an access decision, and how to tell the failure codes apart.

## What you will learn

After this module, you can:

- describe the three parts of a JWT and the claims that Istio uses;
- write a RequestAuthentication with an issuer and a key set, from `jwks` or `jwksUri`;
- explain why a request without a token still passes a RequestAuthentication;
- require a valid token with an AuthorizationPolicy that uses `requestPrincipals`;
- allow access by a claim with a `when` condition;
- tell a `401` response from a `403` response and find the cause.

## How the module is laid out

**What A JWT Contains** reads the token and the key set in the playground. **RequestAuthentication** tells the sidecar which issuer to trust. **Requiring A Token With AuthorizationPolicy** closes the gap for requests without a token, and a graded lab follows it. **Reading Failures: 401 And 403** closes the module with the causes of each code and the evidence that shows them.

## Before you start

You should know sidecar proxies and the AuthorizationPolicy, and be able to use `kubectl apply` and `kubectl exec`.

## Your playground

Your playground is a `kind` cluster that runs Kubernetes v1.37 and Istio 1.31.4 in sidecar mode, with access logging turned on. The cluster runs these workloads:

| Namespace | Object | What it is |
| --- | --- | --- |
| `starfleet` | `probe` Deployment and Service, label `app: probe` | A small web server (podinfo) on port 9898, with a sidecar |
| `starfleet` | `shuttle` and `scout` pods | Client pods with `curl` and a sidecar |
| `starfleet` | ConfigMap `jwt-demo` | A public key set (key `jwks`) and a signed token (key `token`) |
| `outpost` | `drifter` pod | A client pod with `curl` and no sidecar |

The setup creates a private key, signs the token with it and stores only the public key set and the token. The issuer in the token is `testing@starfleet.example`, and the subject is `shuttle-user`.

Start your playground now and keep it running while you read:

<!-- astrona:playground -->

Check that the pods run and that the ConfigMap exists:

```sh
kubectl -n starfleet get pods
kubectl -n starfleet get configmap jwt-demo
```

No RequestAuthentication or AuthorizationPolicy exists yet, so every request to `probe` passes, with or without a token.

## Terms used in this module

- **Issuer**: the identity provider that signed the token, written in the claim `iss`.
- **Subject**: the user or client that the token describes, written in the claim `sub`.
- **JWKS** (JSON Web Key Set): a JSON document with the public keys that verify token signatures.
- **Claim**: a field in the payload of a token.
- **Request principal**: the identity that Istio builds from a verified token, written `<iss>/<sub>`.
