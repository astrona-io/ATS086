---
exam_objectives:
- Securing Traffic with Network Policies
---
# Playground Guide: Cilium Policies For Layer 7, Entities And DNS

Work in a shell on your own computer. `kubectl`, the Kubernetes command-line tool, normally already points at the playground cluster after the playground starts. A kubeconfig is the file that tells `kubectl` which cluster to use and which credentials to send. To be sure that you work on the playground and not on another cluster, select the playground's kubeconfig and check the context:

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-playground-010-03)"
test "$(kubectl config current-context)" = "kind-astro-ats-086-playground-010-03" || exit 1
```

The `test` line stops the shell when the context belongs to another cluster. Keep this shell open while you work through the pages of the module.

## Look at the starting state

This playground is a two-node `kind` cluster with Cilium 1.21.0-pre.4 as the only network plugin. The `starfleet` namespace runs the `probe` pod (podinfo on TCP 9898) behind the `probe` Service, and the `shuttle` client pod. The `outpost` namespace runs the `drifter` client pod. Both clients contain `curl` and `nslookup`. No policy exists.

```sh
kubectl -n starfleet get pods --show-labels
kubectl -n outpost get pods --show-labels
kubectl get networkpolicy,ciliumnetworkpolicy -A
kubectl get ciliumclusterwidenetworkpolicy
```

Without a policy, both clients reach every path of `probe`:

```sh
kubectl -n starfleet exec shuttle -- curl -s -m 3 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/version
kubectl -n outpost exec drifter -- curl -s -m 3 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

Both print `200`.

## Try it

Write each policy to a file and apply it with `kubectl apply -f`. Then repeat the two requests above and compare the answers:

- A CiliumNetworkPolicy that admits `shuttle` to `probe` on TCP 9898 with an HTTP rule for `GET /healthz`. `/version` now gets `403`, and `drifter` times out.
- A CiliumClusterwideNetworkPolicy for the `starfleet` namespace with an `ingressDeny` rule for `outpost` and an `ingress` rule for the `cluster` entity.
- An egress policy for `shuttle` with a DNS rule and a `toFQDNs` rule. Read what the DNS proxy learned with `cilium-dbg fqdn cache list` in the Cilium agent on the node of `shuttle`.

Delete a policy with `kubectl delete -f` before you try the next one, so that only one policy acts at a time.
