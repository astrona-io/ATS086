#!/usr/bin/env bash
# Creates the starting state on the default kind network.
set -euo pipefail
if [[ "$(kubectl config current-context)" != "kind-astro-ats-086-playground-040-03" ]]; then
  printf 'Refusing to operate on another Kubernetes context\n' >&2
  exit 1
fi
bootstrap_directory="$(cd "$(dirname "$0")" && pwd)"
kubectl wait --for=condition=Ready nodes --all --timeout=180s
kubectl apply -f "$bootstrap_directory/manifests/start.yaml"
kubectl -n starfleet wait --for=condition=Ready pod/shuttle pod/scout --timeout=120s
