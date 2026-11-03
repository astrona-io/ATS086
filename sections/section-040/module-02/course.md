---
draft: true
exam_objectives:
- Implementing Pod-level Authentication and Authorization
---
# Authorizing Workload Identity

Mutual TLS proves who the caller is. It does not decide what the caller may do. A workload with a valid certificate can still call every endpoint of every service in the mesh. Authorization closes this gap. In Istio, an AuthorizationPolicy resource tells a sidecar which verified callers and which kinds of requests it must allow.

This module explains how the sidecar evaluates these policies, how a caller is named by its identity, how request attributes such as the HTTP method narrow a rule, and how the order of evaluation decides the result.

The module has four parts. The first part explains the policy structure, the actions and the evaluation order. The second part explains identities, request conditions and troubleshooting. A graded lab follows the second part. The third part lists the source, port and path fields, and the fourth part builds deny and default deny patterns. The summary closes the module.

## Learning objectives

After this module you can:

- Explain what an AuthorizationPolicy adds to mutual TLS.
- Write a policy that allows one workload identity and nothing else.
- Use the HTTP method and path to narrow a rule.
- Explain the order in which CUSTOM, DENY and ALLOW policies are evaluated.
- Explain why an ALLOW policy turns every other request into a denial.
- Describe what a denied request looks like to the caller.
- Find the reason for a denial from the sidecar log and the policy list.

## Before you start

You need to know the SPIFFE identity of a workload and how PeerAuthentication works. Your playground is a kind cluster with Istio 1.30.7 in sidecar mode and the namespace `starfleet` already set to strict mutual TLS. The cluster has these workloads:

| Namespace | Object | What it is |
| --- | --- | --- |
| `starfleet` | Deployment `probe` and Service `probe` | A small HTTP server on port 9898, with a sidecar |
| `starfleet` | Pods `shuttle` and `scout` | Client pods with a sidecar, using the service accounts `shuttle` and `scout` |
| `outpost` | Pod `drifter` | A client pod with no sidecar |

Launch the playground:

<!-- astrona:playground -->

Check the starting state:

```sh
kubectl -n starfleet get peerauthentication
kubectl get authorizationpolicy -A
kubectl -n starfleet get pod shuttle scout -o jsonpath='{range .items[*]}{.metadata.name}{": "}{.spec.serviceAccountName}{"\n"}{end}'
```

Strict mode is on, and no AuthorizationPolicy exists. Every request from a pod with a sidecar is therefore allowed, including the requests from `scout`.

## Terms used in this module

- **AuthorizationPolicy** is the Istio resource that allows or denies requests at the sidecar of the target workload.
- **Principal** is the verified identity of the caller, taken from its certificate, in the form `<trust domain>/ns/<namespace>/sa/<service account>`.
- **Action** is what a policy does when its rules match: `ALLOW`, `DENY`, `AUDIT` or `CUSTOM`.
- **Operation** is the part of a rule that describes the request, for example the method, the path or the port.

## What you will have built at the end

In the playground, `probe` accepts requests only from the identity of `shuttle`. A request from `shuttle` returns `200`. A request from `scout` reaches the sidecar of `probe` and is answered with `403`. A request from `drifter` still fails, because strict mode refuses it first.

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

A request that returns `200` passed mutual TLS and the authorization rules. A request that returns `403` passed mutual TLS and was refused by a rule. A request that fails with no HTTP status was refused earlier, at the connection. Keep these three outcomes apart, because each one points to a different place to look.

Wait a few seconds after each change before you test. The control plane needs a moment to send the new rules to the sidecars.

## Common pitfalls

- Treating mutual TLS as authorization. It proves identity only.
- Writing a principal for a workload that has no sidecar. It has no certificate to match.
- Forgetting that one ALLOW policy denies everything that it does not list.
- Testing with the wrong client and misreading `403` as a network fault.
