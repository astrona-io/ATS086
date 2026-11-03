---
draft: true
exam_objectives:
- Implementing Pod-level Authentication and Authorization
---
# Ambient Mode And Ztunnel Identity

Sidecars are one way to give each workload an identity and mutual TLS. Istio also has ambient mode, which moves that work out of the pod. The exam may ask which component holds the identity and enforces mTLS in each mode, so this part compares them. The playground uses sidecar mode, so this part names the differences and does not ask you to install anything.

## What changes in ambient mode

In sidecar mode, an Envoy proxy runs inside every pod and handles the certificate and the mTLS handshake. In ambient mode, no proxy runs in the application pod. A node-level agent called ztunnel (zero trust tunnel) runs on every node as a DaemonSet. It handles layer 4 traffic: it opens the mTLS connection to the ztunnel of the destination node and passes the traffic on.

Layer 7 features, such as HTTP method rules, need a waypoint proxy. A waypoint is an Envoy proxy that you deploy per namespace or per service account, and traffic passes through it only when you ask for it.

## Identity stays the same

The workload identity does not change. It is still a SPIFFE (Secure Production Identity Framework for Everyone) identity of the form `spiffe://cluster.local/ns/<namespace>/sa/<service-account>`. ztunnel requests a certificate for each service account that has pods on its node, and it uses the right one for each connection. A `principals` rule in an AuthorizationPolicy therefore uses the same string in both modes.

## Choosing a mode per namespace

Sidecar mode is enabled with the label `istio-injection=enabled` on the namespace. Ambient mode is enabled with the label `istio.io/dataplane-mode=ambient`. The label is read when pods start in sidecar mode, so pods must restart to get a sidecar. In ambient mode, no restart is needed, because the application pod does not change.

<!-- astrona:playground:renew -->

Read the label that selects the mode in the playground namespace.

```sh
kubectl get namespace starfleet --show-labels
```

The output shows `istio-injection=enabled`, so the namespace uses sidecars and has no ambient label.

## What PeerAuthentication does in ambient mode

PeerAuthentication still exists and still sets the mTLS mode. In ambient mode, ztunnel enforces it at layer 4. AuthorizationPolicy rules that use only layer 4 fields, such as `principals` or `namespaces`, are enforced by ztunnel. Rules that use HTTP fields need a waypoint, and ztunnel does not enforce them.

This is a point where exam questions look for care. If a policy has an HTTP method rule and no waypoint, the rule is not enforced by ztunnel. Istio does not silently ignore the rule in a way that allows traffic, but you should verify the behaviour with a test request.

## Trade-offs

Ambient mode has no sidecar to inject, upgrade or restart, and it uses less memory per pod. It adds a shared component on each node, which handles the traffic of many workloads. Sidecar mode isolates the proxy per pod and enforces layer 7 rules without extra components. A cluster can use both modes in different namespaces.

## What you know now

Ambient mode moves the mTLS work to ztunnel on each node and uses a waypoint for layer 7. SPIFFE identities, PeerAuthentication and layer 4 authorization stay the same. The namespace label selects the mode.

## Common pitfalls

> [!WARNING]
> - **Writing HTTP rules in ambient mode without a waypoint.** ztunnel works at layer 4 and does not enforce them.
> - **Mixing both labels on one namespace.** Choose one data plane mode per namespace.
> - **Changing the sidecar label and expecting running pods to change.** Sidecar pods must restart.
