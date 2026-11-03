#!/usr/bin/env bash
# Every Cilium agent reports Wireguard encryption
set -uo pipefail
fail() { echo "FAIL: $*"; exit 1; }
pass() { echo "PASS: $*"; exit 0; }
http_code() { kubectl -n "$1" exec "$2" -- curl -s -m 8 -o /dev/null -w '%{http_code}' "$3" 2>/dev/null || true; }
pods="$(kubectl -n kube-system get pods -l k8s-app=cilium -o name)"
[ -n "$pods" ] || fail "no Cilium agent pods found"
for pod in $pods; do
  line="$(kubectl -n kube-system exec "$pod" -c cilium-agent -- cilium-dbg status 2>/dev/null | grep -i 'Encryption')"
  echo "$line" | grep -qi 'wireguard' || fail "$pod reports: ${line:-no encryption line}"
done
pass "every agent reports Wireguard"
