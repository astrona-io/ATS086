---
draft: true
exam_objectives:
- Implementing Pod-level Authentication and Authorization
---
# Mutual TLS Between Workloads

Inside a cluster, any pod can send a request to any other pod unless something stops it. The caller can claim any identity it likes, and the traffic crosses the network in plain form. Mutual TLS (mTLS) fixes both problems at the connection level. Both sides present a certificate, each side checks the certificate of the other, and the traffic is encrypted.

In Istio, the sidecar proxy next to each pod does this work, so the application needs no change. This module explains where the identity of a workload comes from, how the sidecars set up mTLS and how a PeerAuthentication resource decides whether plain connections are still accepted.

The module has four parts. The first part explains sidecar injection, the workload identity and the certificates. The second part explains the PeerAuthentication modes, their scopes and how to verify the result. A graded lab follows the second part. The third part compares ambient mode and ztunnel with sidecars, and the fourth part covers probes, port exclusions and clients outside the mesh. The summary closes the module.

## Learning objectives

After this module you can:

- Explain how a namespace label makes Istio add a sidecar to each new pod.
- Describe the identity of a workload as a SPIFFE name built from namespace and service account.
- Explain how istiod issues, delivers and rotates workload certificates.
- Describe what happens in a mutual TLS handshake between two sidecars.
- Name the PeerAuthentication modes and say what each one accepts.
- Choose a scope: mesh, namespace or workload, and state which one wins.
- Verify that a plain client is rejected and a mesh client is accepted.

## Before you start

You need to know what a service account is, what a sidecar container is and how TLS certificates identify a server.

Your playground is a kind cluster with Istio 1.30.7 in sidecar mode. The Helm charts install the Istio base resources and the control plane, called istiod. The cluster has these workloads:

| Namespace | Object | What it is |
| --- | --- | --- |
| `starfleet` | Deployment `probe` and Service `probe` | A small HTTP server on port 9898, with a sidecar |
| `starfleet` | Pods `shuttle` and `scout` | Client pods with `curl` and a sidecar, each with its own service account |
| `outpost` | Pod `drifter` | A client pod with `curl` and no sidecar |

The namespace `starfleet` has the label `istio-injection=enabled`. The namespace `outpost` has no label. Launch the playground:

<!-- astrona:playground -->

Check the starting state:

```sh
kubectl -n starfleet get pods -o jsonpath='{range .items[*]}{.metadata.name}{": "}{.spec.containers[*].name}{"\n"}{end}'
kubectl -n outpost get pods -o jsonpath='{range .items[*]}{.metadata.name}{": "}{.spec.containers[*].name}{"\n"}{end}'
kubectl get peerauthentication -A
```

Each pod in `starfleet` lists its own container and the container `istio-proxy`. The pod `drifter` lists only its own container. No PeerAuthentication exists, so the mesh is in its default mode.

## Terms used in this module

- **Sidecar** is a proxy container that runs in the same pod as the application and handles its network traffic.
- **istiod** is the Istio control plane. It injects sidecars, issues certificates and sends configuration to the proxies.
- **SPIFFE identity** is a name in the form `spiffe://cluster.local/ns/<namespace>/sa/<service account>` that is written into a workload certificate.
- **mTLS (mutual TLS)** is TLS in which both sides present and verify a certificate.
- **PeerAuthentication** is the Istio resource that sets which kinds of connections a workload accepts.

## What you will have built at the end

In the playground, the namespace `starfleet` accepts only mutual TLS. A request from `shuttle` to `probe` still returns `200`, because both pods have a sidecar. A request from `drifter` fails, because it has no sidecar and no certificate.

## How to work with the playground

The playground is a disposable cluster. Nothing you do in it affects another environment, and it is removed when you finish the module. This means you can make mistakes on purpose and learn from the result.

Work in this order:

1. Read the module text first, so that the terms are known before you type a command.
2. Connect `kubectl` to the playground cluster with the kubeconfig that Astrona prints for it.
3. Check the starting state before you change anything. Write down what you see, so that you can compare it later.
4. Make one change at a time. After each change, run the command that shows its effect.
5. Save every configuration to a file first, then apply the file. A saved file can be read again, changed and applied again.
6. When something does not work, read the object with `kubectl describe` and the events at the end of its output before you guess.

The playground has no task and no grading. A graded lab follows the module and uses a separate environment. In the lab, a validation script checks the result with the same kind of commands that you use here.

## Why the order matters

Network and security settings often fail silently. A policy that has a typo in a label still applies, and it selects nothing. A tunnel that is configured but blocked by a firewall still shows a correct configuration. For this reason, each part ends with a check that shows the effect of the change and not only the setting. Get used to proving the effect with a request, a status line or a log line, because a configuration file alone proves nothing.

## How to read the result of each check

A pod with a sidecar lists two or more container names. A pod without one lists only the containers of the application. The absence of a PeerAuthentication means that no mode was set by you, so the default applies. If a later check disagrees with these facts, stop and find out why before you continue.

## Common pitfalls

- Labeling a namespace and expecting running pods to get a sidecar. Pods must be recreated.
- Using the default service account for all workloads, so that they share one identity.
- Switching to strict mode before all clients have sidecars.
- Testing from a pod without a sidecar and reading the failure as a fault of the mesh.
