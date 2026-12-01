#!/usr/bin/env bash
# Installs the stack, then creates the starting state.
set -euo pipefail
if [[ "$(kubectl config current-context)" != "kind-astro-ats-086-playground-010-04" ]]; then
  printf 'Refusing to operate on another Kubernetes context\n' >&2
  exit 1
fi
bootstrap_directory="$(cd "$(dirname "$0")" && pwd)"
charts="$(mktemp -d)"
trap 'rm -rf "$charts"' EXIT
curl --fail --silent --show-error --location --max-time 120 https://helm.cilium.io/cilium-1.21.0-pre.4.tgz -o "$charts/cilium.tgz"
python3 - "$charts/cilium.tgz" <<'CHECKSUM'
import hashlib, sys
assert hashlib.sha256(open(sys.argv[1], 'rb').read()).hexdigest() == 'c913f29730b65d916433a19eed24c557db2c6fa75d4039e03895f0aa09f51bb2', 'Chart checksum differs'
CHECKSUM
helm upgrade --install cilium "$charts/cilium.tgz" --namespace kube-system --values "$bootstrap_directory/values.yaml" --wait --timeout 300s
kubectl -n kube-system rollout status daemonset/cilium --timeout=300s
kubectl -n kube-system rollout status deployment/hubble-relay --timeout=300s
kubectl -n kube-system rollout status deployment/hubble-ui --timeout=300s
kubectl wait --for=condition=Ready nodes --all --timeout=180s
kubectl apply -f "$bootstrap_directory/manifests/start.yaml"
kubectl -n starfleet rollout status deployment/probe --timeout=180s
kubectl -n starfleet wait --for=condition=Ready pod/shuttle --timeout=120s
kubectl -n outpost wait --for=condition=Ready pod/drifter --timeout=120s
