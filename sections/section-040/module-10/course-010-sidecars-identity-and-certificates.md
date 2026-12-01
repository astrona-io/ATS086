---
draft: true
exam_objectives:
- Implementing Pod-level Authentication and Authorization
---
# Sidecars, Identity And Certificates

Before two workloads can trust each other, each needs a proof of identity that the other can check. Istio builds this proof from the Kubernetes service account of the pod. This part explains how the sidecar gets into the pod, how the pod receives a certificate and what the certificate says.

## Sidecar injection

Istio adds the sidecar when a pod is created. The Istio control plane registers a mutating admission webhook with the Kubernetes API server. When a pod is created in a namespace that carries the label `istio-injection=enabled`, the API server sends the pod specification to the webhook, and the webhook returns a changed specification.

The change has two parts:

- A container named `istio-proxy` is added. It runs Envoy, the proxy that handles the traffic.
- An init container, or a node-level network plugin, sets traffic redirection rules. Incoming and outgoing TCP traffic of the pod is redirected to the proxy, so the application connects as usual and the proxy handles the connection.

Because injection happens at creation time, pods that already run are not changed. After you label a namespace, recreate the pods, for example with `kubectl rollout restart deployment/<name>`. To see whether a pod has a sidecar, list its container names.

## Workload identity

A certificate needs a name that cannot be faked. Istio uses the Kubernetes service account of the pod. The identity has the form:

```text
spiffe://cluster.local/ns/starfleet/sa/shuttle
```

The parts are the trust domain (`cluster.local` by default), the namespace and the service account name. SPIFFE (Secure Production Identity Framework for Everyone) is the standard that defines this format. In Istio authorization rules, the same identity is written without the prefix, as `cluster.local/ns/starfleet/sa/shuttle`.

Two pods that use the same service account share one identity. For this reason, each workload that needs its own access rules needs its own service account. The pods `shuttle` and `scout` in the playground use different service accounts for this purpose.

## How a pod gets its certificate

The proxy in a new pod does not start with a certificate. It asks for one:

1. The proxy starts together with a small agent that talks to istiod. The agent holds the service account token of the pod.
2. The agent creates a private key in memory and sends a certificate signing request to istiod, together with the token.
3. istiod checks the token with the Kubernetes API. The token proves which namespace and service account the pod belongs to.
4. istiod acts as a certificate authority. It signs a certificate that has the SPIFFE identity as its subject alternative name.
5. The agent gives the certificate and the key to Envoy over the secret discovery service (SDS), an interface that lets a proxy receive and replace certificates without a restart.

The private key never leaves the pod. The certificates are short-lived, with a default lifetime of 24 hours. The agent asks for a new certificate before the old one expires, and Envoy loads it without dropping connections.

## The handshake between two sidecars

When `shuttle` calls `probe`, the traffic does not go directly between the two application containers:

1. The application in `shuttle` opens a connection to the Service `probe`. The redirection rules send it to the local proxy.
2. The proxy of `shuttle` knows from the configuration that the destination has a sidecar. By default, Istio detects this and chooses mutual TLS automatically.
3. The proxy of `shuttle` opens a TLS connection to the proxy of `probe`, and the two proxies exchange certificates.
4. Each proxy checks that the other certificate is signed by the Istio certificate authority and has an expected identity.
5. The proxy of `probe` decrypts the request and passes it to the application over the local connection.

The application of `probe` sees a plain request. The proxy can attach the verified identity of the caller to its authorization checks, which the second module of this section uses.

## What the default allows

In the default mode, the proxy of a workload accepts both mutual TLS and plain traffic. This lets a mesh grow step by step: workloads with sidecars use mTLS between themselves, and old clients without sidecars keep working. The price is that a plain connection is not encrypted and has no verified identity. To forbid plain connections, you set a strict mode with a PeerAuthentication resource.

## Looking at the certificate

You can read the certificate that the proxy holds. The proxy keeps its certificates in its secret store and reports them through its admin interface. A direct way to see what is served is to use `curl -v` from a sidecar pod, because the sidecar adds the mutual TLS. The simpler check in the playground is to read the proxy configuration status and logs:

```sh
kubectl -n starfleet logs deploy/probe -c istio-proxy --tail=20
```

The log of the proxy shows requests with their response codes. Istio reports a connection that fails because of TLS in the response flags of the log line.

## What you know now

A namespace label makes the webhook of istiod add the sidecar to each new pod. The identity of a workload comes from its service account and is written into a certificate as a SPIFFE name. istiod checks the service account token, signs a short-lived certificate and delivers it over SDS. Two sidecars set up mutual TLS between them without any change in the applications. By default, a sidecar also accepts plain traffic.

## Certificate lifetime and rotation in detail

The default lifetime of a workload certificate is 24 hours. The agent in the pod renews it when a part of the lifetime has passed, so there is always a valid certificate in use. The old certificate stays valid until it expires, which means a renewal never breaks an open connection.

If istiod is not reachable at renewal time, the proxy keeps using the current certificate. The agent retries. A longer outage than the remaining lifetime ends in handshake failures, because a proxy refuses an expired certificate.

## The trust anchor

Each proxy also receives the root certificate of the Istio certificate authority. The proxy uses it to check the certificate of the peer. A certificate that is not signed by this root is refused, even if its identity looks right. For this reason, a pod cannot invent an identity: it has no way to get a signed certificate for a service account that is not its own.

## Where to look when a pod has no certificate

If a proxy never becomes ready, the usual cause is a failed certificate request. Read the log of the `istio-proxy` container and look for messages about the certificate or about the connection to istiod. A common cause is a network rule that blocks the path from the pod to istiod.

## What you know now, in steps

1. The label on the namespace triggers the webhook.
2. The webhook adds the proxy container and the redirection rules.
3. The agent proves its identity to istiod with the service account token.
4. istiod signs a certificate with the SPIFFE name.
5. The proxies use the certificates to set up mutual TLS between the pods.

## Common pitfalls

- Recreating no pods after labeling the namespace.
- Sharing a service account between workloads that need different access.
- Expecting the application to see the TLS. The proxy ends it.
- Assuming the default mode blocks plain clients. It accepts them.
