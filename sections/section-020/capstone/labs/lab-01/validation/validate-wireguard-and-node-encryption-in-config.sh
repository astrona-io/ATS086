#!/usr/bin/env bash
# The ConfigMap enables WireGuard and node encryption
set -uo pipefail
fail() { echo "FAIL: $*"; exit 1; }
pass() { echo "PASS: $*"; exit 0; }
http_code() { kubectl -n "$1" exec "$2" -- curl -s -m 8 -o /dev/null -w '%{http_code}' "$3" 2>/dev/null || true; }
w="$(kubectl -n kube-system get configmap cilium-config -o jsonpath='{.data.enable-wireguard}' 2>/dev/null)"
n="$(kubectl -n kube-system get configmap cilium-config -o jsonpath='{.data.encrypt-node}' 2>/dev/null)"
[ "$w" = "true" ] || fail "enable-wireguard is '$w', expected 'true'"
[ "$n" = "true" ] || fail "encrypt-node is '$n', expected 'true'"
pass "WireGuard and node encryption are enabled"
