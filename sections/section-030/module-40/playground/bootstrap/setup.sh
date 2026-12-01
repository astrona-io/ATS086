#!/usr/bin/env bash
# Installs the stack, creates the certificates, then creates the starting state.
set -euo pipefail
if [[ "$(kubectl config current-context)" != "kind-astro-ats-086-playground-030-04" ]]; then
  printf 'Refusing to operate on another Kubernetes context\n' >&2
  exit 1
fi
bootstrap_directory="$(cd "$(dirname "$0")" && pwd)"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
helm upgrade --install eg oci://docker.io/envoyproxy/gateway-helm --version v1.10.0 --namespace envoy-gateway-system --create-namespace --wait --timeout 300s
kubectl -n envoy-gateway-system rollout status deployment/envoy-gateway --timeout=300s
kubectl create namespace starfleet --dry-run=client -o yaml | kubectl apply -f -

# Two certificate authorities: starfleet-ca signs server certificates, crew-ca signs client certificates.
cat > "$work/ca.cnf" <<'CNF'
[req]
distinguished_name = dn
x509_extensions = ext
prompt = no
[dn]
CN = Starfleet Lab CA
[ext]
basicConstraints = critical, CA:TRUE
keyUsage = critical, keyCertSign, cRLSign
subjectKeyIdentifier = hash
CNF
openssl req -x509 -newkey rsa:2048 -nodes -days 30 -config "$work/ca.cnf" -keyout "$work/starfleet-ca.key" -out "$work/starfleet-ca.crt"
sed 's/Starfleet Lab CA/Crew Lab CA/' "$work/ca.cnf" > "$work/crew-ca.cnf"
openssl req -x509 -newkey rsa:2048 -nodes -days 30 -config "$work/crew-ca.cnf" -keyout "$work/crew-ca.key" -out "$work/crew-ca.crt"

# sign <name> <ca> <subject CN> <extensions file>
sign() {
  openssl req -new -newkey rsa:2048 -nodes -subj "/CN=$3" -keyout "$work/$1.key" -out "$work/$1.csr"
  openssl x509 -req -days 30 -in "$work/$1.csr" -CA "$work/$2.crt" -CAkey "$work/$2.key" -set_serial "0x$(openssl rand -hex 8)" -extfile "$4" -extensions ext -out "$work/$1.crt"
}
cat > "$work/probe.ext" <<'CNF'
[ext]
basicConstraints = CA:FALSE
keyUsage = critical, digitalSignature, keyEncipherment
extendedKeyUsage = serverAuth
subjectAltName = DNS:probe.internal.test, DNS:vault.example.test
CNF
sed 's/^subjectAltName = .*/subjectAltName = DNS:bridge.example.test/' "$work/probe.ext" > "$work/bridge.ext"
cat > "$work/shuttle.ext" <<'CNF'
[ext]
basicConstraints = CA:FALSE
keyUsage = critical, digitalSignature, keyEncipherment
extendedKeyUsage = clientAuth
CNF
sign probe starfleet-ca probe.internal.test "$work/probe.ext"
sign bridge starfleet-ca bridge.example.test "$work/bridge.ext"
sign shuttle crew-ca shuttle "$work/shuttle.ext"

# probe-tls: the backend certificate that podinfo serves on port 9899, plus the CA that signed it.
kubectl -n starfleet create secret generic probe-tls --type=kubernetes.io/tls \
  --from-file=tls.crt="$work/probe.crt" --from-file=tls.key="$work/probe.key" --from-file=ca.crt="$work/starfleet-ca.crt" \
  --dry-run=client -o yaml | kubectl apply -f -
# bridge-tls: the certificate of the Gateway listener for bridge.example.test.
kubectl -n starfleet create secret tls bridge-tls --cert="$work/bridge.crt" --key="$work/bridge.key" --dry-run=client -o yaml | kubectl apply -f -
# crew-ca: only the public CA certificate that signs client certificates.
kubectl -n starfleet create secret generic crew-ca --from-file=ca.crt="$work/crew-ca.crt" --dry-run=client -o yaml | kubectl apply -f -
# shuttle-client: the client certificate and key of shuttle, plus the server CA so curl can check servers.
kubectl -n starfleet create secret generic shuttle-client \
  --from-file=tls.crt="$work/shuttle.crt" --from-file=tls.key="$work/shuttle.key" --from-file=ca.crt="$work/starfleet-ca.crt" \
  --dry-run=client -o yaml | kubectl apply -f -

kubectl apply -f "$bootstrap_directory/manifests/start.yaml"
kubectl wait --for=condition=Accepted gatewayclass/eg --timeout=120s
kubectl -n starfleet rollout status deployment/probe --timeout=180s
kubectl -n starfleet wait --for=condition=Ready pod/shuttle --timeout=120s
kubectl -n starfleet wait --for=condition=Programmed gateway/bridge --timeout=180s
