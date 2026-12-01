# Summary

A JWT has a header, a payload of claims and a signature. Anyone can decode and read the claims. The signature proves that the issuer made them. The sidecar verifies the signature with a public key from a key set and checks the expiry. It then builds the request identity from the issuer and the subject in the form `<iss>/<sub>`.

A RequestAuthentication selects workloads and lists the accepted issuers in `jwtRules`. For each issuer, the keys come from `jwksUri`, an address that serves the key set, or from `jwks`, the key set written inline. A token that fails verification is rejected with `401`. A request without a token is not rejected: it passes with no identity.

An AuthorizationPolicy turns the identity into a decision. The value `*` in `requestPrincipals` requires any valid token. An exact value such as `testing@starfleet.example/shuttle-user` allows one subject. A `when` condition on `request.auth.claims[...]` tests single claims. Used together, the two resources reject missing tokens, invalid tokens and unwanted subjects.

The status code names the failing step. A `401` means that the proxy rejected the token because of expiry, issuer, key or place. A `403` means that authorization refused the request. The response body and the proxy log show the reason.

Key facts to remember:

- The identity from a token is `<iss>/<sub>`.
- No token means no identity, not a rejection.
- `requestPrincipals: ["*"]` requires a valid token.
- `401` is verification; `403` is authorization.

<!-- astrona:playground:destroy -->
