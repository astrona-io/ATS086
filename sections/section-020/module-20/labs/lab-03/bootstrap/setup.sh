#!/usr/bin/env bash
# Installs Cilium 1.21.0-pre.4 from the pinned chart, then creates the starting workloads.
set -euo pipefail
context="${ASTRONA_KUBE_CONTEXT:-kind-astro-ats-086-lab-020-02-03}"
if [[ "$(kubectl config current-context)" != "$context" ]]; then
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
# IPsec starts with key ID 3. The namespace annotation records a hash of the
# starting key, so the grader can tell a new key from the old one.
ipsec_key="$(python3 -c 'import secrets; print(secrets.token_hex(20))')"
kubectl -n kube-system create secret generic cilium-ipsec-keys \
  --from-literal=keys="3+ rfc4106(gcm(aes)) $ipsec_key 128" --dry-run=client -o yaml | kubectl apply -f -
helm upgrade --install cilium "$charts/cilium.tgz" --namespace kube-system --values "$bootstrap_directory/values.yaml" --wait --timeout 300s
kubectl -n kube-system rollout status daemonset/cilium --timeout=300s
kubectl wait --for=condition=Ready nodes --all --timeout=180s
kubectl apply -f "$bootstrap_directory/manifests/start.yaml"
kubectl annotate namespace starfleet-086-020-02-03 --overwrite astrona.io/start-key-sha256="$(printf '%s' "$ipsec_key" | python3 -c 'import hashlib, sys; print(hashlib.sha256(sys.stdin.read().encode()).hexdigest())')"
kubectl -n starfleet-086-020-02-03 rollout status deployment/probe --timeout=180s
kubectl -n starfleet-086-020-02-03 wait --for=condition=Ready pod/shuttle --timeout=180s
