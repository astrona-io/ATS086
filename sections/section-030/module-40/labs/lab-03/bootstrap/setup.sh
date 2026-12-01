#!/usr/bin/env bash
set -euo pipefail
context="${ASTRONA_KUBE_CONTEXT:-kind-astro-ats-086-lab-030-04-03}"
if [[ "$(kubectl config current-context)" != "$context" ]]; then
  printf 'Refusing to operate on another Kubernetes context\n' >&2
  exit 1
fi
lab_directory="$(cd "$(dirname "$0")/.." && pwd)"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
namespace=starfleet-086-030-04-03
helm upgrade --install eg oci://docker.io/envoyproxy/gateway-helm --version v1.10.0 --namespace envoy-gateway-system --create-namespace --wait --timeout 300s
kubectl -n envoy-gateway-system rollout status deployment/envoy-gateway --timeout=300s
# new_ca <name>: a self-signed certificate authority in $work/<name>.crt and .key.
new_ca() {
  printf '[req]\ndistinguished_name = dn\nx509_extensions = ext\nprompt = no\n[dn]\nCN = %s\n[ext]\nbasicConstraints = critical, CA:TRUE\nkeyUsage = critical, keyCertSign, cRLSign\nsubjectKeyIdentifier = hash\n' "$1" > "$work/$1.cnf"
  openssl req -x509 -newkey rsa:2048 -nodes -days 30 -config "$work/$1.cnf" -keyout "$work/$1.key" -out "$work/$1.crt"
}
# new_leaf <name> <ca> <serverAuth|clientAuth> [<subjectAltName line>]: a certificate signed by <ca>.
new_leaf() {
  openssl req -new -newkey rsa:2048 -nodes -subj "/CN=$1" -keyout "$work/$1.key" -out "$work/$1.csr"
  printf 'basicConstraints = CA:FALSE\nkeyUsage = critical, digitalSignature, keyEncipherment\nextendedKeyUsage = %s\n%s\n' "$3" "${4:-}" > "$work/$1.ext"
  openssl x509 -req -in "$work/$1.csr" -CA "$work/$2.crt" -CAkey "$work/$2.key" -set_serial "0x$(openssl rand -hex 8)" -days 30 -extfile "$work/$1.ext" -out "$work/$1.crt"
}
kubectl create namespace "$namespace" --dry-run=client -o yaml | kubectl apply -f -
new_ca bridge-ca
new_leaf bridge.example.test bridge-ca serverAuth 'subjectAltName = DNS:bridge.example.test'
kubectl -n "$namespace" create secret tls bridge-tls --cert="$work/bridge.example.test.crt" --key="$work/bridge.example.test.key" --dry-run=client -o yaml | kubectl apply -f -
kubectl -n "$namespace" create configmap bridge-ca --from-file=ca.crt="$work/bridge-ca.crt" --dry-run=client -o yaml | kubectl apply -f -
new_ca client-ca
new_leaf shuttle client-ca clientAuth
kubectl -n "$namespace" create secret tls shuttle-client --cert="$work/shuttle.crt" --key="$work/shuttle.key" --dry-run=client -o yaml | kubectl apply -f -
kubectl -n "$namespace" create configmap client-ca --from-file=ca.crt="$work/client-ca.crt" --dry-run=client -o yaml | kubectl apply -f -
kubectl apply -f "$lab_directory/bootstrap/manifests/start.yaml"
kubectl wait --for=condition=Accepted gatewayclass/eg --timeout=120s
kubectl -n "$namespace" rollout status deployment/probe --timeout=180s
kubectl -n "$namespace" wait --for=condition=Ready pod/shuttle --timeout=180s
kubectl -n "$namespace" wait --for=condition=Programmed gateway/bridge --timeout=180s
