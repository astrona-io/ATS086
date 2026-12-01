#!/usr/bin/env bash
set -euo pipefail
context="${ASTRONA_KUBE_CONTEXT:-kind-astro-ats-086-lab-010-04-02}"
if [[ "$(kubectl config current-context)" != "$context" ]]; then
  printf 'Refusing to operate on another Kubernetes context\n' >&2
  exit 1
fi
solution_directory="$(cd "$(dirname "$0")" && pwd)"
namespace=starfleet-086-010-04-02
# An ingress drop is recorded by the Cilium agent on the node of the probe pod.
node="$(kubectl -n "$namespace" get pod -l app=probe -o jsonpath='{.items[0].spec.nodeName}')"
agent="$(kubectl -n kube-system get pod -l k8s-app=cilium --field-selector "spec.nodeName=$node" -o jsonpath='{.items[0].metadata.name}')"
flow=""
for attempt in $(seq 1 30); do
  flow="$(kubectl -n kube-system exec "$agent" -c cilium-agent -- hubble observe --type policy-verdict --verdict DROPPED --from-pod "$namespace/tug" -o json --last 1 || true)"
  [[ -n "$flow" ]] && break
  sleep 5
done
[[ -n "$flow" ]] || { printf 'No dropped flow from tug found\n' >&2; exit 1; }
kubectl -n "$namespace" create configmap hubble-findings --from-literal=dropped-source=tug --from-literal=drop-flow="$flow" --dry-run=client -o yaml | kubectl apply -f -
kubectl apply -f "$solution_directory/ciliumnetworkpolicy-probe-ingress.yaml"
