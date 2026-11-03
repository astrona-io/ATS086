#!/usr/bin/env bash
# Installs the stack, then creates the starting state.
set -euo pipefail
if [[ "$(kubectl config current-context)" != "kind-astro-ats-086-playground-040-04" ]]; then
  printf 'Refusing to operate on another Kubernetes context\n' >&2
  exit 1
fi
bootstrap_directory="$(cd "$(dirname "$0")" && pwd)"
charts="$(mktemp -d)"
trap 'rm -rf "$charts"' EXIT
curl --fail --silent --show-error --location --max-time 120 https://istio-release.storage.googleapis.com/charts/base-1.30.7.tgz -o "$charts/base.tgz"
python3 - "$charts/base.tgz" <<'CHECKSUM'
import hashlib, sys
assert hashlib.sha256(open(sys.argv[1], 'rb').read()).hexdigest() == '0c025584cd86f193cdd7bbca8a68b39024f4e5ca800ccb04db4fa316158c72ec', 'Chart checksum differs'
CHECKSUM
curl --fail --silent --show-error --location --max-time 120 https://istio-release.storage.googleapis.com/charts/istiod-1.30.7.tgz -o "$charts/istiod.tgz"
python3 - "$charts/istiod.tgz" <<'CHECKSUM'
import hashlib, sys
assert hashlib.sha256(open(sys.argv[1], 'rb').read()).hexdigest() == 'd84a9599a2a192858b2fde4a3c3ff6b86fe61fcc83101f98314026a003036404', 'Chart checksum differs'
CHECKSUM
helm upgrade --install istio-base "$charts/base.tgz" --namespace istio-system --create-namespace --wait --timeout 300s
helm upgrade --install istiod "$charts/istiod.tgz" --namespace istio-system --wait --timeout 300s
kubectl -n istio-system rollout status deployment/istiod --timeout=300s
kubectl apply -f "$bootstrap_directory/manifests/start.yaml"
kubectl -n starfleet rollout status deployment/probe --timeout=240s
kubectl -n starfleet wait --for=condition=Ready pod/shuttle pod/scout --timeout=240s
kubectl -n outpost wait --for=condition=Ready pod/drifter --timeout=120s
openssl genrsa -out "$charts/jwt.key" 2048
python3 - "$charts/jwt.key" "$charts/jwks.json" "$charts/token.txt" <<'JWT'
import base64, json, subprocess, sys, time
key_path, jwks_path, token_path = sys.argv[1:4]
def encode(data):
    return base64.urlsafe_b64encode(data).rstrip(b'=').decode()
modulus = subprocess.check_output(['openssl', 'rsa', '-in', key_path, '-noout', '-modulus']).decode().strip().split('=')[1]
jwks = {'keys': [{'kty': 'RSA', 'alg': 'RS256', 'use': 'sig', 'kid': 'starfleet-demo', 'n': encode(bytes.fromhex(modulus)), 'e': 'AQAB'}]}
open(jwks_path, 'w').write(json.dumps(jwks))
now = int(time.time())
header = encode(json.dumps({'alg': 'RS256', 'typ': 'JWT', 'kid': 'starfleet-demo'}).encode())
payload = encode(json.dumps({'iss': 'testing@starfleet.example', 'sub': 'shuttle-user', 'iat': now, 'exp': now + 2592000}).encode())
signature = subprocess.run(['openssl', 'dgst', '-sha256', '-sign', key_path], input=(header + '.' + payload).encode(), capture_output=True, check=True).stdout
open(token_path, 'w').write(header + '.' + payload + '.' + encode(signature))
JWT
kubectl -n starfleet create configmap jwt-demo --from-file=jwks="$charts/jwks.json" --from-file=token="$charts/token.txt" --dry-run=client -o yaml | kubectl apply -f -
