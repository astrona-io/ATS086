#!/usr/bin/env bash
# Reference solution: patch the Secret with the next key ID and new random key
# material. The agents watch the Secret and install the new key without a restart.
set -euo pipefail
context="${ASTRONA_KUBE_CONTEXT:-kind-astro-ats-086-lab-020-02-03}"
if [[ "$(kubectl config current-context)" != "$context" ]]; then
  printf 'Refusing to operate on another Kubernetes context\n' >&2
  exit 1
fi
current="$(kubectl -n kube-system get secret cilium-ipsec-keys -o jsonpath='{.data.keys}' | base64 -d)"
key_id="${current%%[+ ]*}"
if [[ "$key_id" -ge 15 ]]; then key_id=0; fi
ipsec_key="$(python3 -c 'import secrets; print(secrets.token_hex(20))')"
kubectl -n kube-system create secret generic cilium-ipsec-keys \
  --from-literal=keys="$((key_id + 1))+ rfc4106(gcm(aes)) $ipsec_key 128" --dry-run=client -o yaml | kubectl apply -f -
