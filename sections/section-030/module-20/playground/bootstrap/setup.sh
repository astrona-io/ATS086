#!/usr/bin/env bash
# Installs the stack, then creates the starting state.
set -euo pipefail
if [[ "$(kubectl config current-context)" != "kind-astro-ats-086-playground-030-02" ]]; then
  printf 'Refusing to operate on another Kubernetes context\n' >&2
  exit 1
fi
bootstrap_directory="$(cd "$(dirname "$0")" && pwd)"
charts="$(mktemp -d)"
trap 'rm -rf "$charts"' EXIT
helm upgrade --install eg oci://docker.io/envoyproxy/gateway-helm --version v1.10.0 --namespace envoy-gateway-system --create-namespace --wait --timeout 300s
kubectl -n envoy-gateway-system rollout status deployment/envoy-gateway --timeout=300s
curl --fail --silent --show-error --location --max-time 120 https://charts.jetstack.io/charts/cert-manager-v1.22.0-alpha.0.tgz -o "$charts/cert-manager.tgz"
python3 - "$charts/cert-manager.tgz" <<'CHECKSUM'
import hashlib, sys
assert hashlib.sha256(open(sys.argv[1], 'rb').read()).hexdigest() == '2f69c97394eb0653ad448e590b579835b3752daf54f7fc39413fdbf118ad850c', 'Chart checksum differs'
CHECKSUM
helm upgrade --install cert-manager "$charts/cert-manager.tgz" --namespace cert-manager --create-namespace --set crds.enabled=true --set config.apiVersion=controller.config.cert-manager.io/v1alpha1 --set config.kind=ControllerConfiguration --set config.gatewayAPI.enabled=true --wait --timeout 300s
kubectl apply -f "$bootstrap_directory/manifests/start.yaml"
kubectl wait --for=condition=Accepted gatewayclass/eg --timeout=120s
kubectl wait --for=condition=Ready clusterissuer/starfleet-ca --timeout=180s
kubectl -n starfleet rollout status deployment/probe --timeout=180s
kubectl -n starfleet wait --for=condition=Ready pod/shuttle --timeout=120s
