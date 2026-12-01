#!/usr/bin/env bash
set -euo pipefail
context="${ASTRONA_KUBE_CONTEXT:-kind-astro-ats-086-lab-040-01-01}"
if [[ "$(kubectl config current-context)" != "$context" ]]; then
  printf 'Refusing to operate on another Kubernetes context\n' >&2
  exit 1
fi
solution_directory="$(cd "$(dirname "$0")" && pwd)"
kubectl apply -f "$solution_directory/peerauthentication-default.yaml"
kubectl replace --force -f "$solution_directory/pod-scout.yaml"
kubectl -n starfleet-086-040-01-01 wait --for=condition=Ready pod/scout --timeout=180s
