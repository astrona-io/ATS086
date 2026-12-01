---
exam_objectives:
- Securing Traffic with Network Policies
---
# Playground Guide: Observe And Troubleshoot Policy

Work in a shell on your own computer. `kubectl`, the Kubernetes command-line tool, normally already points at the playground cluster after the playground starts. A kubeconfig is the file that tells `kubectl` which cluster to use and which credentials to send. To be sure that you work on the playground and not on another cluster, select the playground's kubeconfig and check the context:

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-playground-010-04)"
test "$(kubectl config current-context)" = "kind-astro-ats-086-playground-010-04" || exit 1
```

The `test` line stops the shell when the context belongs to another cluster. Keep this shell open while you work through the pages of the module.

## Look at the starting state

This playground is a two-node `kind` cluster with Cilium 1.21.0-pre.4 as the only network plugin. Hubble runs in every Cilium agent, and Hubble Relay and Hubble UI run in `kube-system`. The Hubble UI tab shows the flows of the whole cluster, the same flows that `hubble observe` prints. The `starfleet` namespace runs the `probe` pod (podinfo on TCP 9898) behind the `probe` Service, and the `shuttle` client pod. The `outpost` namespace runs the `drifter` client pod. No policy exists.

```sh
kubectl -n starfleet get pods -o wide --show-labels
kubectl -n kube-system get pods -l k8s-app=cilium -o wide
kubectl -n kube-system get deployment hubble-relay hubble-ui
```

Find the Cilium agent on the node of `probe` and read the endpoints it manages:

```sh
NODE=$(kubectl -n starfleet get pod -l app=probe -o jsonpath='{.items[0].spec.nodeName}')
AGENT=$(kubectl -n kube-system get pod -l k8s-app=cilium --field-selector spec.nodeName=$NODE -o jsonpath='{.items[0].metadata.name}')
kubectl -n kube-system exec $AGENT -c cilium-agent -- cilium-dbg endpoint list
```

## Try it

- Send a request from `shuttle` and read the flow with `hubble observe --to-pod starfleet/probe --last 5` in that agent. Open the `starfleet` namespace in the Hubble UI tab and find the same flow.
- Write a policy that admits only `shuttle` to `probe`, apply it and send a request from `drifter`. Find the drop with `hubble observe --verdict DROPPED --to-pod starfleet/probe`, then with `--type policy-verdict -o json`.
- Enable audit mode on the endpoint of `probe` with `cilium-dbg endpoint config <id> PolicyAuditMode=Enabled` and read the `AUDIT` flows from `drifter`.
- Change the port in your policy to a wrong value and find the fault from the flows alone.
