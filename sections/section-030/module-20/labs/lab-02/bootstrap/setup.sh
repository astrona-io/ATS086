#!/usr/bin/env bash
set -euo pipefail
context="${ASTRONA_KUBE_CONTEXT:-kind-astro-ats-086-lab-030-02-02}"
if [[ "$(kubectl config current-context)" != "$context" ]]; then
  printf 'Refusing to operate on another Kubernetes context\n' >&2
  exit 1
fi
lab_directory="$(cd "$(dirname "$0")/.." && pwd)"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
namespace=starfleet-086-030-02-02
helm upgrade --install eg oci://docker.io/envoyproxy/gateway-helm --version v1.10.0 --namespace envoy-gateway-system --create-namespace --wait --timeout 300s
kubectl -n envoy-gateway-system rollout status deployment/envoy-gateway --timeout=300s
curl --fail --silent --show-error --location --max-time 120 https://charts.jetstack.io/charts/cert-manager-v1.22.0-alpha.0.tgz -o "$work/cert-manager.tgz"
python3 - "$work/cert-manager.tgz" <<'CHECKSUM'
import hashlib, sys
assert hashlib.sha256(open(sys.argv[1], 'rb').read()).hexdigest() == '2f69c97394eb0653ad448e590b579835b3752daf54f7fc39413fdbf118ad850c', 'Chart checksum differs'
CHECKSUM
helm upgrade --install cert-manager "$work/cert-manager.tgz" --namespace cert-manager --create-namespace --set crds.enabled=true --set config.apiVersion=controller.config.cert-manager.io/v1alpha1 --set config.kind=ControllerConfiguration --set config.gatewayAPI.enabled=true --wait --timeout 300s
kubectl apply -f "$lab_directory/bootstrap/manifests/start.yaml"
kubectl -n cert-manager wait --for=condition=Ready certificate/starfleet-ca --timeout=180s
kubectl wait --for=condition=Ready clusterissuer/starfleet-ca --timeout=180s
kubectl -n cert-manager get secret starfleet-ca -o go-template='{{index .data "tls.crt" | base64decode}}' > "$work/starfleet-ca.crt"
kubectl -n "$namespace" create configmap starfleet-ca --from-file=ca.crt="$work/starfleet-ca.crt" --dry-run=client -o yaml | kubectl apply -f -
kubectl apply -f "$lab_directory/bootstrap/manifests/shuttle.yaml"
kubectl wait --for=condition=Accepted gatewayclass/eg --timeout=120s
kubectl -n "$namespace" rollout status deployment/probe --timeout=180s
kubectl -n "$namespace" wait --for=condition=Ready pod/shuttle --timeout=180s
