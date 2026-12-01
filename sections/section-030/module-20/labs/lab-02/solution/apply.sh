#!/usr/bin/env bash
set -euo pipefail
context="${ASTRONA_KUBE_CONTEXT:-kind-astro-ats-086-lab-030-02-02}"
if [[ "$(kubectl config current-context)" != "$context" ]]; then
  printf 'Refusing to operate on another Kubernetes context\n' >&2
  exit 1
fi
solution_directory="$(cd "$(dirname "$0")" && pwd)"
kubectl apply -f "$solution_directory/certificate-bridge-cert.yaml"
kubectl apply -f "$solution_directory/referencegrant-starfleet-gateways.yaml"
kubectl apply -f "$solution_directory/gateway-bridge.yaml"
