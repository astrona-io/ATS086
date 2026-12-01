# Identities, Conditions And Troubleshooting

A rule is only as precise as the way it names the caller and the request. This page explains the source fields, the operation fields, `when` conditions and the way to find the reason for a denial.

## Source fields

The `from.source` block can describe the caller in several ways:

- `principals` lists workload identities from the certificate, as `cluster.local/ns/<namespace>/sa/<service account>`. This needs mutual TLS, because the identity comes from the certificate.
- `namespaces` lists namespaces of the caller. This also needs mutual TLS.
- `ipBlocks` lists source address ranges. The address that the sidecar sees can be changed by a proxy or a load balancer in front, so it is the weakest of the choices.
- `requestPrincipals` lists identities from a JSON Web Token, and it needs a RequestAuthentication resource that validates the token.

Each field has a negative form with the prefix `not`, for example `notPrincipals`. A policy can use it to allow everything except one caller.

## Why principals need mutual TLS

The sidecar takes the principal from the certificate that the caller presented in the handshake. Without mutual TLS, no certificate exists, and the principal is empty. A rule that lists a principal never matches a plain request. In permissive mode, a plain request from a pod without a sidecar fails every principal rule. In strict mode, such a request is refused before the authorization check.

For this reason, authorization by identity is normally combined with strict mutual TLS. Mutual TLS makes sure that the principal is real, and the policy decides what the principal may do.

## Operation fields

The `to.operation` block describes the request:

- `methods` lists HTTP methods, such as `GET`.
- `paths` lists paths. A path may end with `*` for a prefix, or start with `*` for a suffix.
- `ports` lists destination ports of the workload.
- Each has a negative form, for example `notMethods`.

Methods and paths are available only for HTTP traffic. For plain TCP traffic, a rule that uses them does not match, and an ALLOW policy then denies the connection.

## A rule with a method

A rule that allows only reads from `shuttle`:

```yaml
rules:
- from:
  - source:
      principals:
      - cluster.local/ns/starfleet/sa/shuttle
  to:
  - operation:
      methods:
      - GET
```

Inside one rule, the caller and the operation are both required. A `POST` request from `shuttle` does not match, and with only ALLOW policies it is denied with `403`.

## Conditions with when

The `when` block adds checks on attributes of the request. Each condition has a `key` and a list of `values` or `notValues`; one matching value is enough. Common keys are:

- `request.headers[<name>]`, the value of one HTTP header, for example `request.headers[x-crew]`;
- `source.namespace` and `source.principal`, the same facts as in `from`;
- `destination.port`, the port the request arrived on;
- `request.auth.claims[<claim>]`, a claim from a verified JSON Web Token.

A `when` block belongs to its rule, so it limits only that rule. Save this as `authorizationpolicy-probe-env.yaml`. It allows `GET /env` only when the header `x-crew` is `bridge`:

```yaml
apiVersion: security.istio.io/v1
kind: AuthorizationPolicy
metadata:
  name: probe-env
  namespace: starfleet
spec:
  selector:
    matchLabels:
      app: probe
  action: ALLOW
  rules:
  - from:
    - source:
        namespaces:
        - starfleet
    to:
    - operation:
        methods:
        - GET
        paths:
        - /env
    when:
    - key: request.headers[x-crew]
      values:
      - bridge
```

Apply it and compare a request with and without the header:

```sh
kubectl apply -f authorizationpolicy-probe-env.yaml
kubectl -n starfleet exec shuttle -c client -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/env
kubectl -n starfleet exec shuttle -c client -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' -H 'x-crew: bridge' http://probe.starfleet:9898/env
```

The first prints `403`, the second `200`. If the policy for `shuttle` from the previous page is still in place, it also applies, because ALLOW policies add up. Delete `probe-env` when you are done: `kubectl -n starfleet delete authorizationpolicy probe-env`.

A header is set by the client, so it is not a proof of identity. Use principals for identity and headers only for extra limits.

## Finding the reason for a denial

Work in this order:

1. List the policies for the namespace and for the mesh: `kubectl get authorizationpolicy -A`.
2. Read the selected policy and check its selector against the labels of the target pods.
3. Compare the principal in the rule with the service account of the caller. A spelling error in the namespace or the account name is the most common cause.
4. Read the log of the `istio-proxy` container of the target: `kubectl -n starfleet logs deploy/probe -c istio-proxy --tail=20`. A denied request shows the response code `403`.
5. Check that the caller has a sidecar. Without one, a principal rule cannot match.

## Testing from both sides

```sh
kubectl -n starfleet exec shuttle -c client -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
kubectl -n starfleet exec scout -c client -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

With the policy `probe-allow-shuttle` from the previous page, the first request prints `200` and the second prints `403`. The difference is only the service account of the caller.

## Removing access again

To remove the rule, delete the policy with `kubectl delete authorizationpolicy probe-allow-shuttle -n starfleet`. With no ALLOW policy left for the workload, the default changes back, and every caller that passes mutual TLS is allowed again.

## What you know now

A principal names a caller by its certificate identity, and an operation names the request. Fields inside a rule are combined with AND, and entries in a list are combined with OR. DENY wins over ALLOW, and one ALLOW policy denies everything it does not list. A denied HTTP request returns `403`. To find a cause, compare the principal with the service account, the selector with the pod labels, and read the sidecar log.

## Common pitfalls

> [!WARNING]
> - Using `namespaces` or `principals` in permissive mode and expecting plain clients to match.
> - Using HTTP fields on a TCP port.
> - Trusting a header as identity.
> - Spelling the service account in the principal wrongly.
