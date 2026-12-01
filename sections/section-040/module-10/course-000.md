# Mutual TLS Between Workloads

Inside a Kubernetes cluster, any pod can send a request to any other pod. The receiver cannot tell who sent it: a caller can claim any name it likes, and the bytes cross the network in plain text. Mutual TLS (mTLS) fixes both problems at the connection. Both sides show a certificate, each side checks the certificate of the other, and the traffic is encrypted.

Istio, a service mesh, does this work for you. A proxy runs next to each application container, called a sidecar. The sidecars hold the certificates and set up mutual TLS between them, so the applications need no change. A PeerAuthentication resource then decides whether a workload still accepts plain connections.

## What you will learn

After this module, you can:

- explain how a namespace label makes Istio add a sidecar to each new pod;
- describe the identity of a workload as a SPIFFE ID built from its namespace and service account;
- explain how istiod issues, delivers and rotates workload certificates, and inspect them;
- name the PeerAuthentication modes and scopes, and say which scope wins;
- set a different mode for one port with `portLevelMtls`;
- repair a DestinationRule so that a client sidecar uses Istio mutual TLS;
- prove strict mode with one request that must pass and one that must be reset.

## How the module is laid out

You start with **Sidecars, Identity And Certificates**, which follows a new pod from injection to its first certificate. **PeerAuthentication Modes And Verification** sets the mode for a namespace, a workload and a port, and shows the client side of the handshake. **Ambient Mode, SPIRE And Cilium** compares other ways to give workloads an identity. **Probes, Exclusions And Non-Mesh Clients** closes the module with the callers that break when you switch to strict mode.

A lab follows the two parts that teach a graded skill, so you can practise right away.

## Before you start

You should know pods, namespaces, labels and service accounts, and be able to use `kubectl get`, `kubectl apply` and `kubectl exec`. It helps to know that a TLS certificate names its owner and is signed by a certificate authority (CA).

## Your playground

Your playground is a `kind` cluster that runs Kubernetes v1.37 and Istio 1.31.4 in sidecar mode. Helm installed the Istio base resources and the control plane, called istiod. The cluster already runs these workloads:

| Namespace | Object | What it is |
| --- | --- | --- |
| `starfleet` | `probe` Deployment and Service, label `app: probe` | A small web server (podinfo) on port 9898, with a sidecar |
| `starfleet` | `shuttle` and `scout` pods | Client pods with `curl` and a sidecar, each with its own service account |
| `outpost` | `drifter` pod | A client pod with `curl` and no sidecar |

The namespace `starfleet` has the label `istio-injection: enabled`. The namespace `outpost` has none. Start your playground now and keep it running while you read:

<!-- astrona:playground -->

Check the starting state. Istio 1.30 adds its proxy as a native sidecar, which is an init container that keeps running next to the app, so the command lists both kinds of container:

```sh
kubectl -n starfleet get pods -o custom-columns=NAME:.metadata.name,CONTAINERS:.spec.containers[*].name,INIT:.spec.initContainers[*].name
kubectl -n outpost get pods -o custom-columns=NAME:.metadata.name,CONTAINERS:.spec.containers[*].name,INIT:.spec.initContainers[*].name
kubectl get peerauthentication -A
```

Each pod in `starfleet` lists `istio-proxy`. The pod `drifter` lists only `client`. No PeerAuthentication exists, so the mesh runs in its default mode.

## Terms used in this module

- **Sidecar**: a proxy container in the same pod as the application. It handles the network traffic of the pod.
- **istiod**: the Istio control plane. It injects sidecars, signs certificates and sends configuration to the proxies.
- **SPIFFE ID**: a name in the form `spiffe://cluster.local/ns/<namespace>/sa/<service account>`, written into a workload certificate.
- **mTLS (mutual TLS)**: TLS in which both sides show and check a certificate.
- **PeerAuthentication**: the Istio resource that sets which connections a workload accepts.
- **DestinationRule**: the Istio resource that sets how a client sidecar connects to a service, including its TLS mode.
