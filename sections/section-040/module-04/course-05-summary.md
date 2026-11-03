---
draft: true
exam_objectives:
- Implementing Pod-level Authentication and Authorization
---
# Summary

A JWT has a header, a payload of claims and a signature. The claims are encoded and readable by anyone. The signature proves that the issuer made them. The sidecar proxy verifies the signature with a public key from a key set, checks the expiry, and builds the request identity from the issuer and the subject in the form `<iss>/<sub>`.

A RequestAuthentication lists the accepted issuers and where their keys come from, either an address or an inline key set. It rejects tokens that fail verification with 401. It does not reject requests without a token. Those pass with no identity.

An AuthorizationPolicy turns the identity into a decision. The value `*` in `requestPrincipals` requires any valid token, an exact value allows one subject, and a `when` condition tests single claims. Used together, the two resources reject missing tokens, invalid tokens and unwanted subjects.

The status codes name the failing step. A 401 means that the proxy rejected the token because of expiry, issuer, key or place. A 403 means that authorization refused the request. The response body and the proxy log show the reason.

- Identity from a token is `<iss>/<sub>`.
- No token means no identity, not a rejection.
- `requestPrincipals: ["*"]` requires a valid token.
- 401 is verification, 403 is authorization.

<!-- astrona:playground:destroy -->
