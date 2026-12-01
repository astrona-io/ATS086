#!/usr/bin/env bash
set -euo pipefail
context="${ASTRONA_KUBE_CONTEXT:-kind-astro-ats-086-lab-010-04-04}"
if [[ "$(kubectl config current-context)" != "$context" ]]; then
  printf 'Refusing to operate on another Kubernetes context\n' >&2
  exit 1
fi
solution_directory="$(cd "$(dirname "$0")" && pwd)"
namespace=starfleet-086-010-04-04
probe="$(kubectl -n "$namespace" get pod -l app=probe -o jsonpath='{.items[0].metadata.name}')"
node="$(kubectl -n "$namespace" get pod "$probe" -o jsonpath='{.spec.nodeName}')"
agent="$(kubectl -n kube-system get pod -l k8s-app=cilium --field-selector "spec.nodeName=$node" -o jsonpath='{.items[0].metadata.name}')"
endpoint="$(kubectl -n "$namespace" get ciliumendpoint "$probe" -o jsonpath='{.status.id}')"
kubectl -n kube-system exec "$agent" -c cilium-agent -- cilium-dbg endpoint config "$endpoint" PolicyAuditMode=Enabled
kubectl apply -f "$solution_directory/ciliumnetworkpolicy-probe-ingress.yaml"
