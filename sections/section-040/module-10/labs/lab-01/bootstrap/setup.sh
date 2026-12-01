#!/usr/bin/env bash
set -euo pipefail
context="${ASTRONA_KUBE_CONTEXT:-kind-astro-ats-086-lab-040-01-01}"
if [[ "$(kubectl config current-context)" != "$context" ]]; then
  printf 'Refusing to operate on another Kubernetes context\n' >&2
  exit 1
fi
lab_directory="$(cd "$(dirname "$0")/.." && pwd)"
charts="$(mktemp -d)"
trap 'rm -rf "$charts"' EXIT
curl --fail --silent --show-error --location --max-time 120 https://blob.istio.io/istio-release/charts/base-1.31.4.tgz -o "$charts/base.tgz"
python3 - "$charts/base.tgz" <<'CHECKSUM'
import hashlib, sys
assert hashlib.sha256(open(sys.argv[1], 'rb').read()).hexdigest() == '0d02cd6151cb18cc8f32cef7e460f387e2e1f26badb5e628759749790b35004f', 'Chart checksum differs'
CHECKSUM
curl --fail --silent --show-error --location --max-time 120 https://blob.istio.io/istio-release/charts/istiod-1.31.4.tgz -o "$charts/istiod.tgz"
python3 - "$charts/istiod.tgz" <<'CHECKSUM'
import hashlib, sys
assert hashlib.sha256(open(sys.argv[1], 'rb').read()).hexdigest() == '11897560f1d60f0b2a47660757b7a10f3855f0ce3d89ea4391e0249d5453ac2a', 'Chart checksum differs'
CHECKSUM
helm upgrade --install istio-base "$charts/base.tgz" --namespace istio-system --create-namespace --wait --timeout 300s
helm upgrade --install istiod "$charts/istiod.tgz" --namespace istio-system --wait --timeout 300s
kubectl -n istio-system rollout status deployment/istiod --timeout=300s
kubectl apply -f "$lab_directory/bootstrap/manifests/start.yaml"
kubectl -n starfleet-086-040-01-01 rollout status deployment/probe --timeout=240s
kubectl -n starfleet-086-040-01-01 wait --for=condition=Ready pod/shuttle pod/scout --timeout=240s
kubectl -n outpost-086-040-01-01 wait --for=condition=Ready pod/drifter --timeout=180s
