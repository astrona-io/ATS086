---
draft: true
exam_objectives:
- Securing Traffic with Network Policies
---
# Allow One HTTP Path With CiliumNetworkPolicy

Solve this question on: `terminal`

The namespace `starfleet` holds the `probe` Service (port 9898) and the client pod `shuttle`. The pod `drifter` runs in the namespace `outpost`. Today every pod can reach every other pod. The `probe` pods must accept only `GET` requests for the path `/healthz`, and only from the `shuttle` pod.

Connect to the cluster first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-lab-010-03-01)"
```

1. Create a CiliumNetworkPolicy named `probe-l7` in `starfleet`. It must select the pods with the label `app: probe`.
2. Allow ingress from pods with the label `app: shuttle` on TCP port 9898, with an HTTP rule that permits only the method `GET` and the path `/healthz`.
3. When you finish, `shuttle` must get HTTP 200 from `/healthz` and HTTP 403 from `/version`, and `drifter` must not get HTTP 200.

Use the `CiliumNetworkPolicy` kind. Do not delete the policy afterwards.
