# Layer 7 HTTP Rules

A port rule allows or blocks every request on a port. That is too wide when one port serves both a health endpoint and an administration endpoint. A layer 7 rule looks inside each HTTP request and allows only the methods and paths you list. This page adds such a rule and shows how its failure differs from a dropped connection.

## How Cilium reads HTTP

When a `toPorts` entry has a `rules.http` section, Cilium sends the matching connections through an Envoy proxy that runs on the node next to the Cilium agent. Envoy reads each HTTP request and compares its method and path with the rules:

- A request that matches a rule goes on to the pod.
- A request that matches no rule gets an answer from Envoy itself: HTTP `403` with the text `Access denied`.
- A connection from a source that the rule does not name never reaches Envoy. Cilium drops its packets, and the client waits until it gives up.

![Diagram: shuttle passes the layer 4 check and reaches the Envoy proxy, which forwards GET /healthz to probe and answers GET /version with HTTP 403 at once; drifter fails the layer 4 check, its packets are dropped and curl times out with exit code 28](images/l7-vs-l4-failure.svg)

## A rule for one method and one path

This policy allows `shuttle` to send `GET /healthz` to `probe`, and nothing else. Save it as `ciliumnetworkpolicy-probe-l7.yaml`:

```yaml
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: probe-l7
  namespace: starfleet
spec:
  endpointSelector:
    matchLabels:
      app: probe
  ingress:
  - fromEndpoints:
    - matchLabels:
        app: shuttle
    toPorts:
    - ports:
      - port: "9898"
        protocol: TCP
      rules:
        http:
        - method: GET
          path: /healthz
```

Apply it and send four requests: the allowed request, another path, another method, and the allowed request from `drifter`:

```sh
kubectl apply -f ciliumnetworkpolicy-probe-l7.yaml
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/version
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' -X POST http://probe.starfleet:9898/healthz
kubectl -n outpost exec drifter -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

The first request prints `200`. The second and third print `403` at once: the connection is allowed, and Envoy rejects the request. The last prints `000` after five seconds, and curl ends with exit code 28, because `drifter` is not in `fromEndpoints` and its packets are dropped.

## Two kinds of failure

A layer 4 drop gives no answer, and the client waits until its time limit. A layer 7 denial answers at once with HTTP `403`. When a path that the application serves returns `403`, suspect a layer 7 rule. When a request times out, suspect a layer 3 or layer 4 rule.

## Matching fields

An entry in `http` can use `method`, `path`, `host` and `headers`. The values of `method`, `path` and `host` are regular expressions that must match the whole value:

- `path: /healthz` matches that path only.
- `path: /api/.*` matches every path below `/api/`.
- `method: GET|HEAD` matches both methods.

The entries of the `http` list are alternatives: a request is allowed when at least one entry matches. Inside one entry, every field must match. An entry with no fields matches every request.

## Limits

A layer 7 rule applies only to the ports in the same `toPorts` entry. HTTPS traffic is encrypted, so Envoy cannot read the method or the path unless it terminates TLS, which this module does not cover. DNS has its own layer 7 rule, `rules.dns`, which the next page uses. Deny rules cannot hold layer 7 rules.

Delete the policy before you continue:

```sh
kubectl delete -f ciliumnetworkpolicy-probe-l7.yaml
```

## What you know now

A `rules.http` section sends the connections on its ports through Envoy, which allows requests by method, path, host and header. A request that no entry matches gets HTTP `403` at once, and a source that no rule names times out. Method, path and host are regular expressions.

## Common pitfalls

> [!WARNING]
> - **Expecting a timeout from a layer 7 denial.** The client gets `403` at once.
> - **Writing a path prefix without a pattern.** `/api` matches only `/api`. Write `/api/.*` for everything below it.
> - **Adding an entry with no fields to the `http` list.** It matches every request and opens all paths.
> - **Putting a layer 7 rule on an HTTPS port.** Envoy cannot read encrypted requests.
