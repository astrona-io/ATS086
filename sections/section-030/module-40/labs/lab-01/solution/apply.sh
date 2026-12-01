#!/usr/bin/env bash
set -euo pipefail
context="${ASTRONA_KUBE_CONTEXT:-kind-astro-ats-086-lab-030-04-01}"
if [[ "$(kubectl config current-context)" != "$context" ]]; then
  printf 'Refusing to operate on another Kubernetes context\n' >&2
  exit 1
fi
solution_directory="$(cd "$(dirname "$0")" && pwd)"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
kubectl -n starfleet-086-030-04-01 get secret probe-tls -o go-template='{{index .data "ca.crt" | base64decode}}' > "$work/ca.crt"
kubectl -n starfleet-086-030-04-01 create configmap probe-ca --from-file=ca.crt="$work/ca.crt" --dry-run=client -o yaml | kubectl apply -f -
kubectl apply -f "$solution_directory/backendtlspolicy-probe-tls.yaml"
kubectl apply -f "$solution_directory/httproute-bridge.yaml"
