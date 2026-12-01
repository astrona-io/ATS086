#!/usr/bin/env bash
# Reference solution: enable WireGuard, strict ingress mode and strict egress mode in one Helm upgrade, then restart the agents.
set -euo pipefail
context="${ASTRONA_KUBE_CONTEXT:-kind-astro-ats-086-lab-020-cap}"
if [[ "$(kubectl config current-context)" != "$context" ]]; then
  printf 'Refusing to operate on another Kubernetes context\n' >&2
  exit 1
fi
solution_directory="$(cd "$(dirname "$0")" && pwd)"
charts="$(mktemp -d)"
trap 'rm -rf "$charts"' EXIT
curl --fail --silent --show-error --location --max-time 120 https://helm.cilium.io/cilium-1.21.0-pre.4.tgz -o "$charts/cilium.tgz"
python3 - "$charts/cilium.tgz" <<'CHECKSUM'
import hashlib, sys
assert hashlib.sha256(open(sys.argv[1], 'rb').read()).hexdigest() == 'c913f29730b65d916433a19eed24c557db2c6fa75d4039e03895f0aa09f51bb2', 'Chart checksum differs'
CHECKSUM
helm upgrade cilium "$charts/cilium.tgz" --namespace kube-system --reuse-values --values "$solution_directory/values-cilium.yaml" --wait --timeout 300s
kubectl -n kube-system rollout restart daemonset/cilium
kubectl -n kube-system rollout status daemonset/cilium --timeout=300s
