# Sidecars, Identity And Certificates

Before two workloads can trust each other, each needs a proof of identity that the other can check. Istio builds this proof from the Kubernetes service account of the pod. This page follows a new pod: how the sidecar gets in, how the pod receives its certificate, what the certificate says and how it is renewed.

## Sidecar injection

Istio adds the sidecar when a pod is created. istiod registers a mutating admission webhook with the Kubernetes API server. A webhook is a call-out: before the API server stores a new pod, it sends the pod to istiod, and istiod sends back a changed pod. The API server sends the pod only when its namespace has the label `istio-injection: enabled`. A pod can opt out with the label `sidecar.istio.io/inject: "false"`.

The change has two parts:

- A container named `istio-proxy` is added. It runs Envoy, the proxy that handles the traffic, and a small agent called istio-agent. Since Istio 1.27 it is added as a native sidecar: an init container with `restartPolicy: Always`, which Kubernetes starts before the app and keeps running.
- Traffic redirection rules are set up, either by the init container `istio-init` or by the Istio CNI node agent. Every TCP connection in and out of the pod goes through the proxy, so the application connects as usual.

Because injection happens only at creation time, running pods do not change. After you label a namespace, recreate the pods, for example with `kubectl rollout restart deployment/<name>`.

## Workload identity

A certificate needs a name that a pod cannot fake. Istio uses the service account of the pod. The identity is a SPIFFE ID:

```text
spiffe://cluster.local/ns/starfleet/sa/shuttle
```

SPIFFE (Secure Production Identity Framework For Everyone) is the open standard that defines this format. The parts are the trust domain (`cluster.local` by default), the namespace and the service account. Istio writes the ID into the certificate as a subject alternative name (SAN), a field that lists the names a certificate is valid for. In authorization rules you write the same ID without the `spiffe://` prefix: `cluster.local/ns/starfleet/sa/shuttle`.

Two pods with the same service account share one identity. So each workload that needs its own access rules needs its own service account. In the playground, `shuttle` and `scout` use different service accounts for this reason.

![Diagram: istio-agent in the pod sends a CSR with the service account token to istiod, istiod checks the token, signs a certificate with the SPIFFE ID and the agent hands it to Envoy over SDS](images/istiod-certificate-flow.svg)

## How a pod gets its certificate

The proxy in a new pod starts without a certificate. It asks for one:

1. istio-agent creates a private key in memory. It builds a certificate signing request (CSR), a request that asks a CA to sign a public key for a name.
2. The agent sends the CSR to istiod over gRPC, together with the service account token of the pod.
3. istiod asks the Kubernetes API server to check the token. The token proves the namespace and service account of the pod.
4. istiod acts as the CA. It signs a certificate whose SAN is the SPIFFE ID for that service account.
5. The agent hands the certificate and the key to Envoy over the secret discovery service (SDS), an API through which Envoy receives and replaces certificates without a restart.

The private key never leaves the pod. A pod cannot get a certificate for another service account, because it does not have that account's token.

## Rotation

Workload certificates are short-lived. The default lifetime is 24 hours. istio-agent asks for a new certificate before the current one expires and pushes it to Envoy over SDS, so open connections are not dropped. If istiod is down at renewal time, the proxy keeps using its current certificate and the agent retries. An outage longer than the remaining lifetime ends in failed handshakes, because a proxy refuses an expired certificate.

Each proxy also receives the root certificate of the CA, called the trust anchor. It uses the root to check the certificate of the other side. A certificate that the root did not sign is refused, even if its name looks right.

## Inspecting the certificate

`istioctl` is the command-line tool of Istio. It is a separate download that must match the Istio version of the cluster. Its command `istioctl proxy-config secret` asks the proxy of a pod which certificates it holds:

```sh
istioctl proxy-config secret deploy/probe -n starfleet
```

The list has two entries: `default`, the workload certificate, and `ROOTCA`, the trust anchor. Each row shows whether the certificate is valid, its serial number and its start and end dates. The end date is about 24 hours after the start date. Run the command again after a renewal and the serial number has changed.

To read the SPIFFE ID inside the certificate, print the certificate chain and decode it with `openssl`:

```sh
istioctl proxy-config secret deploy/probe -n starfleet -o json \
  | jq -r '[.dynamicActiveSecrets[] | select(.name == "default")][0].secret.tlsCertificate.certificateChain.inlineBytes' \
  | base64 -d | openssl x509 -noout -text | grep -A1 'Subject Alternative Name'
```

The output shows `URI:spiffe://cluster.local/ns/starfleet/sa/probe`.

The playground does not ship `istioctl`, `jq` or `openssl`. You can run these commands from your own machine if you have the tools; the rest of the module only needs `kubectl`.

## The handshake between two sidecars

When `shuttle` calls `probe`, the two applications do not talk directly:

1. The application in `shuttle` opens a connection to the Service `probe`. The redirection rules send it to the local proxy.
2. The proxy of `shuttle` knows from its configuration that `probe` has a sidecar. Istio then picks mutual TLS on its own. This is called auto mTLS.
3. The two proxies run a TLS handshake and exchange certificates.
4. Each proxy checks that the other certificate is signed by the trust anchor. The server side also records the SPIFFE ID of the caller.
5. The proxy of `probe` decrypts the request and passes it to the application over the local connection.

The application in `probe` sees a plain request. The server proxy keeps the verified identity of the caller, so authorization rules can use it.

## What the default allows

By default, a sidecar accepts both mutual TLS and plain connections. This is called permissive mode. It lets a mesh grow step by step: pods with sidecars use mTLS between them, and old clients without sidecars keep working. The price is that a plain connection is not encrypted and has no verified identity.

Try it. Both clients get an answer today:

```sh
kubectl -n starfleet exec shuttle -c client -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
kubectl -n outpost exec drifter -c client -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

Both print `200`. The first connection used mutual TLS; the second was plain text.

## Common pitfalls

> [!WARNING]
> - **Labelling a namespace and expecting running pods to get a sidecar.** Injection happens only when a pod is created. Recreate the pods.
> - **Looking only at `spec.containers` for the proxy.** Since Istio 1.27, `istio-proxy` is a native sidecar and appears under `spec.initContainers`.
> - **Sharing one service account between workloads.** They share one SPIFFE ID, so no rule can tell them apart.
> - **Assuming the default mode blocks plain clients.** Permissive mode accepts them.
