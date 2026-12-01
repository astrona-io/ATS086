#!/usr/bin/env bash
# Installs the stack, then creates the starting state.
set -euo pipefail
if [[ "$(kubectl config current-context)" != "kind-astro-ats-086-playground-030-03" ]]; then
  printf 'Refusing to operate on another Kubernetes context\n' >&2
  exit 1
fi
bootstrap_directory="$(cd "$(dirname "$0")" && pwd)"
charts="$(mktemp -d)"
trap 'rm -rf "$charts"' EXIT
helm upgrade --install eg oci://docker.io/envoyproxy/gateway-helm --version v1.10.0 --namespace envoy-gateway-system --create-namespace --wait --timeout 300s
kubectl -n envoy-gateway-system rollout status deployment/envoy-gateway --timeout=300s
kubectl create namespace starfleet --dry-run=client -o yaml | kubectl apply -f -
cat > "$charts/req.cnf" <<'CNF'
[req]
distinguished_name = dn
x509_extensions = ext
prompt = no
[dn]
CN = bridge.example.test
[ext]
subjectAltName = DNS:bridge.example.test
CNF
openssl req -x509 -newkey rsa:2048 -nodes -days 30 -config "$charts/req.cnf" -keyout "$charts/tls.key" -out "$charts/tls.crt"
kubectl -n starfleet create secret tls bridge-tls --cert="$charts/tls.crt" --key="$charts/tls.key" --dry-run=client -o yaml | kubectl apply -f -
sed 's/bridge/scout/g' "$charts/req.cnf" > "$charts/scout.cnf"
openssl req -x509 -newkey rsa:2048 -nodes -days 30 -config "$charts/scout.cnf" -keyout "$charts/scout.key" -out "$charts/scout.crt"
kubectl -n starfleet create secret tls scout-tls --cert="$charts/scout.crt" --key="$charts/scout.key" --dry-run=client -o yaml | kubectl apply -f -
kubectl apply -f "$bootstrap_directory/manifests/start.yaml"
kubectl wait --for=condition=Accepted gatewayclass/eg --timeout=120s
kubectl -n starfleet rollout status deployment/probe --timeout=180s
kubectl -n starfleet wait --for=condition=Ready pod/shuttle --timeout=120s
