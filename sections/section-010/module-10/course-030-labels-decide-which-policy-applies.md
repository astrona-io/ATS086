---
draft: true
exam_objectives:
- Securing Traffic with Network Policies
---
# Labels Decide Which Policy Applies

A NetworkPolicy never names a pod. It names labels, and the network plugin re-evaluates the match every time a pod or a policy changes. This means that a single label edit can move a pod into a policy or out of it. This part shows what that does to a running pod, because it is the most common reason why a policy that was correct yesterday stops working today.

## Selection is continuous

The Cilium agent on each node watches pods, namespaces and policies. When the labels of a pod change, the agent computes the pod's identity again and applies the policies that match the new labels. No restart of the pod is needed and the pod keeps its IP address.

Start from the state of the previous part: the policies `default-deny-ingress` and `allow-shuttle-to-probe` exist in `starfleet`. The `allow-shuttle-to-probe` policy lets pods with the label `app: shuttle` reach the `probe` pods. First, confirm that `shuttle` still reaches `probe`.

<!-- astrona:playground:renew -->

```sh
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

The command prints `200`. Now change the label of the `shuttle` pod. The option `--overwrite` is needed because the label already exists.

```sh
kubectl -n starfleet label pod shuttle app=shuttle-renamed --overwrite
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

The second request now prints `000` after five seconds. The pod did not change, and the policy did not change. Only the label changed, so the `from` entry no longer matches the pod. Put the label back and the request works again.

```sh
kubectl -n starfleet label pod shuttle app=shuttle --overwrite
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

## The same rule works in the other direction

A label can also pull a pod into a policy. A pod that no policy selects is open. If you give it a label that a policy selects, the policy starts to apply at once.

Run a second pod in `starfleet` that has no `app` label. The `default-deny-ingress` policy selects every pod, so this pod already refuses incoming connections. The policy `allow-shuttle-to-probe` selects only pods with `app: probe`, so the new pod gets no allow rule.

```sh
kubectl -n starfleet run lonely --image=curlimages/curl:8.22.0 --restart=Never --command -- sleep 3600
kubectl -n starfleet wait --for=condition=Ready pod/lonely --timeout=60s
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://$(kubectl -n starfleet get pod lonely -o jsonpath='{.status.podIP}'):9898/
```

The `lonely` pod runs no server, but the request shows the policy at work: the connection does not reach the pod, so `curl` waits and prints `000` after the timeout. Delete the pod when you finish.

```sh
kubectl -n starfleet delete pod lonely
```

## Labels on the workload template

Pods that a Deployment creates take their labels from `spec.template.metadata.labels`. The Deployment `probe` has the label `app: probe` there. If you edit the labels of one running pod by hand, the Deployment does not change them back, because its selector still matches. A manual label on one pod therefore creates a pod that behaves differently from its replicas. Change labels in the template, so every replica gets the same ones.

A second effect matters for security. A user who is allowed to edit pods can add a label that a policy selects. That user can open a path for the pod without having the right to edit NetworkPolicy objects. Treat the right to patch pod labels as a sensitive permission in clusters that use labels as the basis of their policies.

## Namespace labels follow the same rule

A `namespaceSelector` matches the labels of a namespace in the same way. Every namespace has the label `kubernetes.io/metadata.name` with its own name, set by the API server, so a rule can name a namespace safely. Any other namespace label can be edited by users who have the right to patch namespaces.

```sh
kubectl get namespace outpost --show-labels
```

## What you know now

A policy matches labels, and the match is checked again after every label change. A pod moves into or out of a policy as soon as its labels change, and its IP address stays the same. Labels on a Deployment template apply to all replicas, and labels on a single pod apply to that pod only. The right to change labels is, in effect, a part of the right to change policy.

The open question is how to test a policy so that you can tell a block from other failures. The next part answers it.

## Common pitfalls

> [!WARNING]
> - **Changing a label on one pod to test something and forgetting it.** The pod stays outside its policy until you restore the label.
> - **Selecting by a label that users can edit.** Anyone who can patch pods can then change which policy applies.
> - **Editing labels on a running pod instead of the Deployment template.** The next rollout removes the edit, and the change confuses you in between.
