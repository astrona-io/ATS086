# Authorizing Workload Identity

Mutual TLS proves who the caller is. It does not decide what the caller may do. A workload with a valid certificate can still call every endpoint of every service in the mesh. Authorization closes this gap. In Istio, an AuthorizationPolicy tells the sidecar of a workload which callers and which kinds of requests it lets through.

The decision is made in the sidecar of the workload that receives the request, before the request reaches the application. So the application needs no access code of its own.

## What you will learn

After this module, you can:

- write a policy that allows one workload identity and nothing else;
- explain the actions `ALLOW`, `DENY`, `AUDIT` and `CUSTOM`, and the order in which the sidecar checks them;
- explain why `spec: {}` denies everything while `rules: [{}]` allows everything;
- name callers by `principals` and `namespaces`, and requests by `methods`, `paths` and `ports`;
- add a `when` condition on a request header;
- build a deny pattern for writes and find the reason for a `403`.

## How the module is laid out

You start with **Authorization Policy Structure And Evaluation**, which explains the fields, the actions and the evaluation order. **Identities, Conditions And Troubleshooting** names callers by their certificate identity, adds `when` conditions and finds the cause of a denial. **Sources, Ports And Paths** covers the remaining source and operation fields. **Deny And Default Deny Patterns** closes the module with the policy sets that real clusters use.

A lab follows the two parts that teach a graded skill, so you can practise right away.

## Before you start

You should know the SPIFFE ID of a workload and how a PeerAuthentication in `STRICT` mode works. You should be able to use `kubectl apply` and `kubectl exec`.

## Your playground

Your playground is a `kind` cluster that runs Kubernetes v1.37 and Istio 1.31.4 in sidecar mode, with access logging turned on. The namespace `starfleet` already requires strict mutual TLS. The cluster runs these workloads:

| Namespace | Object | What it is |
| --- | --- | --- |
| `starfleet` | `probe` Deployment and Service, label `app: probe` | A small web server (podinfo) on port 9898, with a sidecar |
| `starfleet` | `shuttle` and `scout` pods | Client pods with `curl` and a sidecar, using the service accounts `shuttle` and `scout` |
| `outpost` | `drifter` pod | A client pod with `curl` and no sidecar |

Start your playground now and keep it running while you read:

<!-- astrona:playground -->

Check the starting state:

```sh
kubectl -n starfleet get peerauthentication
kubectl get authorizationpolicy -A
kubectl -n starfleet get pods -o custom-columns=NAME:.metadata.name,SA:.spec.serviceAccountName
```

Strict mode is on, and no AuthorizationPolicy exists. So every request from a pod with a sidecar is allowed, including the requests from `scout`.

## Terms used in this module

- **AuthorizationPolicy**: the Istio resource that allows or denies requests at the sidecar of the target workload.
- **Principal**: the verified identity of the caller, taken from its certificate, written `<trust domain>/ns/<namespace>/sa/<service account>`.
- **Action**: what a policy does when one of its rules matches: `ALLOW`, `DENY`, `AUDIT` or `CUSTOM`.
- **Operation**: the part of a rule that describes the request, such as the method, the path or the port.

## How to read the result of each check

A request that returns `200` passed mutual TLS and the authorization rules. A request that returns `403` passed mutual TLS and was refused by a rule. A request that ends with status `000` was refused earlier, at the connection. Each outcome points to a different place to look. Wait a few seconds after each change: istiod needs a moment to send the new rules to the sidecars.
