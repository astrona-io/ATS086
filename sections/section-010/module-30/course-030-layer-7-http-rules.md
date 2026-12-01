---
draft: true
exam_objectives:
- Securing Traffic with Network Policies
---
# Layer 7 HTTP Rules

A port rule allows or blocks every request on a port. That is too wide when one port serves a health endpoint and an administration endpoint. A layer 7 rule looks inside the HTTP request and allows a method and a path. This part adds such a rule and shows how its failure differs from a layer 4 drop.

## How Cilium reads HTTP

When a rule has an `http` section, Cilium sends the matching traffic through an Envoy proxy that runs next to the agent on the node. Envoy reads each HTTP request and compares the method and path with the rules. The traffic that matches no rule is rejected by the proxy with an HTTP response. Traffic from sources that the rule does not name is dropped before it reaches the proxy.

## A rule for one method and one path

Save this as `ciliumnetworkpolicy-probe-l7.yaml`. It allows `shuttle` to send `GET /healthz` to `probe`:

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

<!-- astrona:playground:renew -->

Apply it and send three requests: the allowed path, another path and the allowed path from `drifter`.

```sh
kubectl apply -f ciliumnetworkpolicy-probe-l7.yaml
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/version
kubectl -n outpost exec drifter -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

The first request prints `200`. The second prints `403`: the connection is allowed and the proxy rejects the path. The third prints `000` after the time limit, because `drifter` is not in `fromEndpoints` and its packets are dropped.

## Two kinds of failure

This is the main lesson of the part. A layer 4 drop gives no answer, and the client waits. A layer 7 denial gives an answer at once: the proxy returns HTTP `403` with the text `Access denied`. When you see a `403` on a path that the application serves, suspect a layer 7 rule. When you see a timeout, suspect a layer 3 or layer 4 rule.

## Matching fields

A rule in `http` can use `method`, `path`, `host` and `headers`. The values for `method`, `path` and `host` are regular expressions. The path `/healthz` matches that path only. A prefix needs a pattern such as `/api/.*`. A rule list holds alternatives: a request is allowed when at least one entry matches, and all fields inside one entry must match.

## Limits

A layer 7 rule applies to the ports listed in the same `toPorts` entry. HTTPS traffic is encrypted, so the proxy cannot read it without terminating TLS, which this module does not cover. Other protocols have their own rule kinds, such as DNS and Kafka.

## What you know now

A layer 7 rule redirects the traffic to Envoy, which allows requests by method, path, host and header. A denied request returns HTTP `403`, and a request from an unlisted source times out. Method, path and host are regular expressions.

## Common pitfalls

> [!WARNING]
> - **Expecting a timeout from a layer 7 denial.** The client receives `403` at once.
> - **Writing a path prefix without a pattern.** `/api` matches only `/api`. Write `/api/.*` for everything below it.
> - **Putting a layer 7 rule on an HTTPS port.** The proxy cannot read encrypted requests.
