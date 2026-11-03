---
draft: true
exam_objectives:
- Implementing Pod-level Authentication and Authorization
---
# What A JWT Contains

A JWT is a string with three parts separated by dots: the header, the payload and the signature. Each of the first two parts is JSON that is encoded with base64url. The proxy checks the signature with a public key. If it matches, the claims in the payload can be trusted. This part reads the token in the playground.

## The three parts

- The **header** names the signing algorithm in `alg` (here `RS256`, an RSA signature with SHA-256) and the key in `kid`.
- The **payload** holds the claims. Common claims are `iss` (the issuer), `sub` (the subject), `aud` (the audience), `iat` (issued at) and `exp` (expiry time, in seconds since 1970).
- The **signature** is made with the private key of the issuer over the header and the payload.

A reader can decode the payload without a key, because it is only encoded. Do not put secrets in a token. Only the signature stops someone from changing it.

<!-- astrona:playground:renew -->

Read the token from the ConfigMap and decode the payload. The `cut` command takes the second part, and `base64 -d` decodes it. The tail of a base64url string may need padding, so the command adds it.

```sh
TOKEN="$(kubectl -n starfleet get configmap jwt-demo -o jsonpath='{.data.token}')"
echo "$TOKEN" | cut -d. -f2 | tr '_-' '/+' | awk '{ while (length($0) % 4) $0 = $0 "="; print }' | base64 -d; echo
```

The output is a JSON object with the claims `iss`, `sub`, `iat` and `exp`. The `iss` value is `testing@starfleet.example`.

## The key set

The public side of the signing key is a JWKS. Print it from the ConfigMap.

```sh
kubectl -n starfleet get configmap jwt-demo -o jsonpath='{.data.jwks}'; echo
```

The output is one JSON object with a `keys` list. Each key has a `kid`, the key type `kty`, and the values `n` and `e` of the RSA public key. The `kid` in the header of the token selects the key in this list.

## How verification works

The sidecar proxy of the destination workload receives the request, reads the token from the `Authorization: Bearer` header and finds the key with the same `kid`. It verifies the signature and then checks `exp`. If all checks pass, the proxy records the identity as `<iss>/<sub>`, for the policy engine to use. The application receives the request as usual.

## What you know now

A JWT is a header, claims and a signature. The claims are readable by anyone, and the signature proves that the issuer made them. The proxy verifies the signature with a key from a key set, checks the expiry, and builds the request identity from the issuer and the subject.

## Common pitfalls

> [!WARNING]
> - **Believing that the payload is secret.** It is encoded, not encrypted.
> - **Ignoring `exp`.** An expired token is rejected even if the signature is correct.
> - **Mixing up the key set and the token.** The key set verifies tokens and is not a credential.
