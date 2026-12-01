#!/usr/bin/env bash
set -euo pipefail
context="${ASTRONA_KUBE_CONTEXT:-kind-astro-ats-086-lab-010-04-02}"
if [[ "$(kubectl config current-context)" != "$context" ]]; then
  printf 'Refusing to operate on another Kubernetes context\n' >&2
  exit 1
fi
lab_directory="$(cd "$(dirname "$0")/.." && pwd)"
charts="$(mktemp -d)"
trap 'rm -rf "$charts"' EXIT
curl --fail --silent --show-error --location --max-time 120 https://helm.cilium.io/cilium-1.21.0-pre.4.tgz -o "$charts/cilium.tgz"
python3 - "$charts/cilium.tgz" <<'CHECKSUM'
import hashlib, sys
assert hashlib.sha256(open(sys.argv[1], 'rb').read()).hexdigest() == 'c913f29730b65d916433a19eed24c557db2c6fa75d4039e03895f0aa09f51bb2', 'Chart checksum differs'
CHECKSUM
helm upgrade --install cilium "$charts/cilium.tgz" --namespace kube-system --values "$lab_directory/bootstrap/values.yaml" --wait --timeout 300s
kubectl -n kube-system rollout status daemonset/cilium --timeout=300s
kubectl -n kube-system rollout status deployment/hubble-relay --timeout=300s
kubectl -n kube-system rollout status deployment/hubble-ui --timeout=300s
kubectl wait --for=condition=Ready nodes --all --timeout=180s
for attempt in $(seq 1 60); do
  kubectl get crd ciliumnetworkpolicies.cilium.io ciliumclusterwidenetworkpolicies.cilium.io >/dev/null 2>&1 && break
  sleep 3
done
kubectl wait --for=condition=Established crd/ciliumnetworkpolicies.cilium.io crd/ciliumclusterwidenetworkpolicies.cilium.io --timeout=180s
kubectl apply -f "$lab_directory/bootstrap/manifests/start.yaml"
kubectl -n starfleet-086-010-04-02 rollout status deployment/probe --timeout=180s
kubectl -n starfleet-086-010-04-02 wait --for=condition=Ready pod/shuttle --timeout=180s
kubectl -n starfleet-086-010-04-02 wait --for=condition=Ready pod/tug --timeout=180s
kubectl -n outpost-086-010-04-02 wait --for=condition=Ready pod/drifter --timeout=180s
