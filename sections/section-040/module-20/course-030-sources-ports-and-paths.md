# Sources, Ports And Paths

An AuthorizationPolicy rule has three blocks: `from` for the source, `to` for the operation and `when` for conditions. A good policy uses the narrowest field for each job. This page lists the source and operation fields that go beyond a single principal and shows how they combine.

## Source fields

The `from.source` block describes the caller. The fields are these.

- `principals` lists SPIFFE identities of the caller, such as `cluster.local/ns/starfleet/sa/shuttle`. They need mTLS.
- `namespaces` lists the namespaces of the caller, also from the certificate.
- `ipBlocks` lists the IP addresses or ranges of the direct peer of the proxy.
- `remoteIpBlocks` lists the original client address, which the proxy derives from a trusted header such as `X-Forwarded-For`.
- `requestPrincipals` lists identities from a JWT.

Each field has a `not` version, such as `notPrincipals` and `notNamespaces`, that matches everything except the list.

## Operation fields

The `to.operation` block describes the request: `hosts`, `ports`, `methods` and `paths`. For TCP traffic only `ports` is available, because the proxy cannot read HTTP.

Paths accept exact values, prefixes with a trailing `*`, and suffixes with a leading `*`. For example `/healthz` matches one path, and `/api/*` matches every path that starts with `/api/`.

## How the fields combine

Inside one rule, the blocks `from`, `to` and `when` combine with AND. Inside one block, different fields combine with AND, and the values of one field combine with OR. Several entries in the `from` list combine with OR.

Save this policy as `authorizationpolicy-probe-read.yaml`. It allows callers from the namespace `starfleet` to send `GET` requests to two paths.

```yaml
apiVersion: security.istio.io/v1
kind: AuthorizationPolicy
metadata:
  name: probe-read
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
        - /healthz
        - /readyz
```

ALLOW policies add up, so first remove the policies from the earlier pages. Then apply this one and test an allowed path and a path that is not listed.

```sh
kubectl -n starfleet delete authorizationpolicy --all
kubectl apply -f authorizationpolicy-probe-read.yaml
kubectl -n starfleet exec shuttle -c client -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
kubectl -n starfleet exec shuttle -c client -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/version
```

The first request prints `200`. The second prints `403`, because the path `/version` is not in the list and an ALLOW policy denies everything that it does not list. Policy changes take a few seconds to reach the sidecars, so repeat a request that still shows the old result.

## `ipBlocks` and `remoteIpBlocks`

These two fields are often confused. `ipBlocks` matches the address of the connection that the proxy sees. Behind a load balancer, that is the balancer address, not the user. `remoteIpBlocks` matches the original client address, but only if the mesh is configured to trust the forwarding header and the number of trusted proxies. Without that setting, the value cannot be trusted.

## Ports

A rule with `ports` matches the port of the workload, not of the Service. If the Service port is 80 and the container port is 9898, use 9898 in the policy. This is a common mistake when a rule seems to match nothing. Ports are written as strings:

```yaml
    to:
    - operation:
        ports:
        - "9898"
```

## What you know now

Source fields name the caller by identity, namespace or address. Operation fields name the host, port, method and path. Values in one field are alternatives and different fields must all match. Policies use the workload port, and `remoteIpBlocks` needs trusted forwarding configuration.

## Common pitfalls

> [!WARNING]
> - **Using the Service port in a rule.** The proxy sees the container port.
> - **Using `ipBlocks` behind a load balancer.** It matches the balancer, not the user.
> - **Writing several sources as separate fields and expecting OR.** Fields in one block combine with AND, so use separate list entries for OR.
